import tempfile
from decimal import Decimal
from pathlib import Path
from django.test import TestCase
from django.core.management import call_command
from django.core.management.base import CommandError
from reconcile.cleaning import clean_reference, clean_monetary_value
from reconcile.models import Location, SystemARecord, SystemBEntry
from reconcile.compare import reconcile_for_org, MASKED_EXTERNAL_LOCATION


class DataCleaningHelperTests(TestCase):
    def test_clean_reference_standard(self):
        self.assertEqual(clean_reference("REC-1001"), "REC-1001")

    def test_clean_reference_lowercase(self):
        # Edge case from system_b.csv: rec1034 -> REC-1034
        self.assertEqual(clean_reference("rec1034"), "REC-1034")

    def test_clean_reference_spaces_and_hyphens(self):
        # Edge case from system_b.csv: ' REC - 1070 ' -> REC-1070
        self.assertEqual(clean_reference(" REC - 1070 "), "REC-1070")

    def test_clean_reference_bare_digits(self):
        # Edge case from system_b.csv: '1112' -> REC-1112
        self.assertEqual(clean_reference("1112"), "REC-1112")

    def test_clean_reference_blank_and_none(self):
        self.assertIsNone(clean_reference(""))
        self.assertIsNone(clean_reference("   "))
        self.assertIsNone(clean_reference(None))

    def test_clean_monetary_value_standard(self):
        self.assertEqual(clean_monetary_value("88969.92"), Decimal("88969.92"))

    def test_clean_monetary_value_indian_comma_format(self):
        # Edge case from system_b.csv: '1,25,400.00' -> Decimal('125400.00')
        self.assertEqual(clean_monetary_value("1,25,400.00"), Decimal("125400.00"))

    def test_clean_monetary_value_blank_becomes_none(self):
        # Critical rule: Blank must be None, NOT Decimal('0.00')
        self.assertIsNone(clean_monetary_value(""))
        self.assertIsNone(clean_monetary_value("   "))
        self.assertIsNone(clean_monetary_value(None))

    def test_clean_monetary_value_invalid_string(self):
        self.assertIsNone(clean_monetary_value("not-a-number"))


class ImportCommandTransactionAndRollbackTests(TestCase):
    def test_import_command_success_with_actual_datasets(self):
        call_command("import_data")
        self.assertEqual(Location.objects.count(), 5)
        self.assertEqual(SystemARecord.objects.count(), 120)
        self.assertEqual(SystemBEntry.objects.count(), 121)

    def test_import_command_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # Valid location
            with open(tmp_path / "locations.csv", "w", encoding="utf-8") as f:
                f.write("location_id,org_id,location_name\nLOC-999,ORG-A,Test Location\n")

            # Row 3 contains invalid monetary value "INVALID_MONEY"
            with open(tmp_path / "system_a.csv", "w", encoding="utf-8") as f:
                f.write(
                    "record_id,location_id,event_date,category_code,actor_id,base_value,adjustment,total_value,state\n"
                    "REC-9001,LOC-999,2026-01-01,CAT-01,USR-01,100.00,10.00,110.00,CONFIRMED\n"
                    "REC-9002,LOC-999,2026-01-01,CAT-01,USR-01,INVALID_MONEY,10.00,110.00,CONFIRMED\n"
                )

            with open(tmp_path / "system_b.csv", "w", encoding="utf-8") as f:
                f.write(
                    "entry_id,record_ref,location_id,recorded_on,value,label\n"
                    "ENT/9001,REC-9001,LOC-999,2026-01-01,110.00,Test\n"
                )

            with self.assertRaises(CommandError) as ctx:
                call_command("import_data", datasets_dir=str(tmp_path))

            error_msg = str(ctx.exception)
            self.assertIn("system_a.csv", error_msg)
            self.assertIn("Row 3", error_msg)
            self.assertIn("INVALID_MONEY", error_msg)

            # Rollback check
            self.assertFalse(Location.objects.filter(location_id="LOC-999").exists())
            self.assertFalse(SystemARecord.objects.filter(record_id="REC-9001").exists())
            self.assertFalse(SystemBEntry.objects.filter(entry_id="ENT/9001").exists())


class ComparisonEngineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Load the complete actual dataset into the test database once
        call_command("import_data")

    def test_missing_in_b_identified(self):
        # REC-1015 is in System A (LOC-103, ORG-A) but missing in System B
        results = reconcile_for_org("ORG-A", reason_filter="MISSING_IN_B")
        rec_ids = [r["record_id"] for r in results]
        self.assertIn("REC-1015", rec_ids)
        item = next(r for r in results if r["record_id"] == "REC-1015")
        self.assertEqual(item["location"], "LOC-103")
        self.assertIsNone(item["b_value"])
        self.assertIsNone(item["difference"])

        # REC-1061 is in System A (LOC-202, ORG-B) but missing in System B
        results_b = reconcile_for_org("ORG-B", reason_filter="MISSING_IN_B")
        self.assertIn("REC-1061", [r["record_id"] for r in results_b])

    def test_orphan_in_b_identified(self):
        # ENT/2026/4901 has ref REC-1999 at LOC-102 (ORG-A), no matching A record
        results = reconcile_for_org("ORG-A", reason_filter="ORPHAN_IN_B")
        orphan_refs = [r["record_id"] for r in results]
        self.assertIn("REC-1999", orphan_refs)
        item = next(r for r in results if r["record_id"] == "REC-1999")
        self.assertEqual(item["location"], "LOC-102")
        self.assertIsNone(item["a_value"])
        self.assertEqual(item["b_value"], "41250.00")

    def test_duplicate_in_b_identified(self):
        # REC-1042: System A has 112837.06. System B has two entries of 112837.06.
        # Combined = 225674.12 != 112837.06 -> DUPLICATE_IN_B
        results = reconcile_for_org("ORG-A", reason_filter="DUPLICATE_IN_B")
        dup_ids = [r["record_id"] for r in results]
        self.assertIn("REC-1042", dup_ids)
        item = next(r for r in results if r["record_id"] == "REC-1042")
        self.assertEqual(item["a_value"], "112837.06")
        self.assertEqual(item["b_value"], "225674.12")
        self.assertEqual(item["difference"], "112837.06")
        self.assertEqual(len(item["b_entries"]), 2)

    def test_legitimate_split_entry_not_flagged(self):
        # REC-1055: System A total = 179877.32.
        # System B has ENT/2026/4055 (71950.93) + ENT/2026/4903 (107926.39) = 179877.32.
        # Must NOT be flagged as DUPLICATE_IN_B or VALUE_MISMATCH!
        results = reconcile_for_org("ORG-A")
        flagged_rec_ids = [r["record_id"] for r in results]
        self.assertNotIn("REC-1055", flagged_rec_ids)

    def test_split_entry_with_missing_value_not_allowed(self):
        # Construct synthetic split with one None value: cannot validate split
        loc = Location.objects.get(location_id="LOC-101")
        SystemARecord.objects.create(
            record_id="REC-SPLIT-FAIL",
            location=loc,
            event_date="2026-01-01",
            category_code="CAT-01",
            base_value=Decimal("100.00"),
            adjustment=Decimal("0.00"),
            total_value=Decimal("100.00"),
            state="CONFIRMED",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-1",
            record_ref="REC-SPLIT-FAIL",
            record_ref_raw="REC-SPLIT-FAIL",
            location=loc,
            recorded_on="2026-01-01",
            value=Decimal("50.00"),
            value_raw="50.00",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-2",
            record_ref="REC-SPLIT-FAIL",
            record_ref_raw="REC-SPLIT-FAIL",
            location=loc,
            recorded_on="2026-01-01",
            value=None,  # Missing amount
            value_raw="",
        )

        results = reconcile_for_org("ORG-A", reason_filter="DUPLICATE_IN_B")
        split_fail = [r for r in results if r["record_id"] == "REC-SPLIT-FAIL"]
        self.assertEqual(len(split_fail), 1)
        self.assertIn("blank/missing values", split_fail[0]["details"])

    def test_valid_split_with_location_mismatch(self):
        # Even if values sum up, an entry with mismatched location MUST be flagged as LOCATION_MISMATCH
        loc_a = Location.objects.get(location_id="LOC-101")
        loc_other = Location.objects.get(location_id="LOC-102")
        SystemARecord.objects.create(
            record_id="REC-SPLIT-LOC",
            location=loc_a,
            event_date="2026-01-01",
            category_code="CAT-01",
            base_value=Decimal("100.00"),
            adjustment=Decimal("0.00"),
            total_value=Decimal("100.00"),
            state="CONFIRMED",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-LOC-1",
            record_ref="REC-SPLIT-LOC",
            record_ref_raw="REC-SPLIT-LOC",
            location=loc_a,
            recorded_on="2026-01-01",
            value=Decimal("60.00"),
            value_raw="60.00",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-LOC-2",
            record_ref="REC-SPLIT-LOC",
            record_ref_raw="REC-SPLIT-LOC",
            location=loc_other,  # Different location!
            recorded_on="2026-01-01",
            value=Decimal("40.00"),
            value_raw="40.00",
        )

        results = reconcile_for_org("ORG-A")
        # Must NOT be flagged as DUPLICATE_IN_B
        self.assertFalse(any(r["record_id"] == "REC-SPLIT-LOC" and r["reason"] == "DUPLICATE_IN_B" for r in results))
        # Must be flagged as LOCATION_MISMATCH for ENT/SPLIT-LOC-2
        loc_mismatch = [r for r in results if r["record_id"] == "REC-SPLIT-LOC" and r["reason"] == "LOCATION_MISMATCH"]
        self.assertEqual(len(loc_mismatch), 1)
        self.assertIn("LOC-102", loc_mismatch[0]["details"])

    def test_valid_split_with_date_mismatch(self):
        # Even if values sum up, an entry with mismatched date MUST be flagged as DATE_MISMATCH
        loc_a = Location.objects.get(location_id="LOC-101")
        SystemARecord.objects.create(
            record_id="REC-SPLIT-DATE",
            location=loc_a,
            event_date="2026-01-01",
            category_code="CAT-01",
            base_value=Decimal("100.00"),
            adjustment=Decimal("0.00"),
            total_value=Decimal("100.00"),
            state="CONFIRMED",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-DATE-1",
            record_ref="REC-SPLIT-DATE",
            record_ref_raw="REC-SPLIT-DATE",
            location=loc_a,
            recorded_on="2026-01-01",
            value=Decimal("50.00"),
            value_raw="50.00",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/SPLIT-DATE-2",
            record_ref="REC-SPLIT-DATE",
            record_ref_raw="REC-SPLIT-DATE",
            location=loc_a,
            recorded_on="2026-01-05",  # Different date!
            value=Decimal("50.00"),
            value_raw="50.00",
        )

        results = reconcile_for_org("ORG-A")
        self.assertFalse(any(r["record_id"] == "REC-SPLIT-DATE" and r["reason"] == "DUPLICATE_IN_B" for r in results))
        date_mismatch = [r for r in results if r["record_id"] == "REC-SPLIT-DATE" and r["reason"] == "DATE_MISMATCH"]
        self.assertEqual(len(date_mismatch), 1)
        self.assertIn("2026-01-05", date_mismatch[0]["details"])

    def test_value_mismatch_base_value_recorded(self):
        # REC-1003 in ORG-B: System A total=121388.01, System B recorded base_value 94834.38
        results = reconcile_for_org("ORG-B", reason_filter="VALUE_MISMATCH")
        item = next(r for r in results if r["record_id"] == "REC-1003")
        self.assertEqual(item["a_value"], "121388.01")
        self.assertEqual(item["b_value"], "94834.38")
        self.assertEqual(item["difference"], "26553.63")

    def test_value_mismatch_blank_value(self):
        # REC-1050 in ORG-B: System B value is blank
        results = reconcile_for_org("ORG-B", reason_filter="VALUE_MISMATCH")
        item = next(r for r in results if r["record_id"] == "REC-1050")
        self.assertEqual(item["a_value"], "160405.85")
        self.assertIsNone(item["b_value"])
        self.assertIsNone(item["difference"])
        self.assertIn("blank or missing", item["details"])

    def test_value_mismatch_indian_commas(self):
        # REC-1064 in ORG-A: parsed from '1,25,400.00' -> 125400.00 vs 183244.16
        results = reconcile_for_org("ORG-A", reason_filter="VALUE_MISMATCH")
        item = next(r for r in results if r["record_id"] == "REC-1064")
        self.assertEqual(item["a_value"], "183244.16")
        self.assertEqual(item["b_value"], "125400.00")
        self.assertEqual(item["difference"], "57844.16")

    def test_date_mismatch_identified(self):
        # REC-1009 in ORG-B: A is 2026-03-31, B recorded_on is 2026-04-02
        results = reconcile_for_org("ORG-B", reason_filter="DATE_MISMATCH")
        item = next(r for r in results if r["record_id"] == "REC-1009")
        self.assertEqual(item["a_date"], "2026-03-31")
        self.assertEqual(item["b_date"], "2026-04-02")
        self.assertEqual(item["location"], "LOC-201")

    def test_voided_record_identified(self):
        # REC-1019 in ORG-B: System A state=VOIDED with active entry ENT/2026/4019
        results = reconcile_for_org("ORG-B", reason_filter="VOIDED_RECORD")
        item = next(r for r in results if r["record_id"] == "REC-1019")
        self.assertEqual(item["record_id"], "REC-1019")
        self.assertEqual(item["a_value"], "57092.35")
        self.assertEqual(item["b_value"], "57092.35")
        self.assertIn("VOIDED in System A", item["details"])

    def test_voided_record_with_zero_b_value_sum(self):
        # A VOIDED record with B sum equal to Decimal("0.00") must return "0.00", NOT None
        loc_b = Location.objects.get(location_id="LOC-201")
        SystemARecord.objects.create(
            record_id="REC-VOID-ZERO",
            location=loc_b,
            event_date="2026-01-01",
            category_code="CAT-01",
            base_value=Decimal("50.00"),
            adjustment=Decimal("0.00"),
            total_value=Decimal("50.00"),
            state="VOIDED",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/VOID-ZERO-1",
            record_ref="REC-VOID-ZERO",
            record_ref_raw="REC-VOID-ZERO",
            location=loc_b,
            recorded_on="2026-01-01",
            value=Decimal("0.00"),  # Legit zero value
            value_raw="0.00",
        )

        results = reconcile_for_org("ORG-B", reason_filter="VOIDED_RECORD")
        void_zero = next(r for r in results if r["record_id"] == "REC-VOID-ZERO")
        self.assertEqual(void_zero["b_value"], "0.00")
        self.assertIsNotNone(void_zero["b_value"])

    def test_cross_tenant_rec_1077_from_org_a_perspective(self):
        # REC-1077: System A is at LOC-102 (ORG-A). System B is at LOC-201 (ORG-B).
        # For ORG-A:
        # - Must be visible as LOCATION_MISMATCH
        # - Primary location must be LOC-102
        # - System B's location LOC-201 must be MASKED as [EXTERNAL_LOCATION]
        # - LOC-201 must NEVER appear in details or location!
        results = reconcile_for_org("ORG-A", reason_filter="LOCATION_MISMATCH")
        rec_1077 = [r for r in results if r["record_id"] == "REC-1077"]
        self.assertEqual(len(rec_1077), 1)
        item = rec_1077[0]
        self.assertEqual(item["location"], "LOC-102")
        self.assertIn(MASKED_EXTERNAL_LOCATION, item["details"])
        self.assertNotIn("LOC-201", item["details"])
        self.assertNotIn("LOC-201", item["location"])

    def test_cross_tenant_rec_1077_from_org_b_perspective(self):
        # REC-1077 from ORG-B's perspective:
        # - System B entry ENT/2026/4077 was recorded at LOC-201 (ORG-B)
        # - System A record belongs to LOC-102 (ORG-A)
        # - Must be visible to ORG-B as LOCATION_MISMATCH
        # - Primary location must be LOC-201
        # - System A's location LOC-102 must be MASKED as [EXTERNAL_LOCATION]
        # - LOC-102 must NEVER appear in details or location!
        results = reconcile_for_org("ORG-B", reason_filter="LOCATION_MISMATCH")
        rec_1077 = [r for r in results if r["record_id"] == "REC-1077"]
        self.assertEqual(len(rec_1077), 1)
        item = rec_1077[0]
        self.assertEqual(item["location"], "LOC-201")
        self.assertIn(MASKED_EXTERNAL_LOCATION, item["details"])
        self.assertNotIn("LOC-102", item["details"])
        self.assertNotIn("LOC-102", item["location"])

    def test_cross_tenant_date_mismatch_from_both_perspectives(self):
        # Create a synthetic cross-tenant record where date also differs:
        # System A at LOC-101 (ORG-A), date 2026-02-01
        # System B at LOC-201 (ORG-B), date 2026-02-05
        loc_a = Location.objects.get(location_id="LOC-101")
        loc_b = Location.objects.get(location_id="LOC-201")
        SystemARecord.objects.create(
            record_id="REC-CROSS-DATE",
            location=loc_a,
            event_date="2026-02-01",
            category_code="CAT-01",
            base_value=Decimal("200.00"),
            adjustment=Decimal("0.00"),
            total_value=Decimal("200.00"),
            state="CONFIRMED",
        )
        SystemBEntry.objects.create(
            entry_id="ENT/CROSS-DATE",
            record_ref="REC-CROSS-DATE",
            record_ref_raw="REC-CROSS-DATE",
            location=loc_b,
            recorded_on="2026-02-05",
            value=Decimal("200.00"),
            value_raw="200.00",
        )

        # From ORG-A perspective: both LOCATION_MISMATCH and DATE_MISMATCH
        res_a_loc = reconcile_for_org("ORG-A", reason_filter="LOCATION_MISMATCH")
        self.assertTrue(any(r["record_id"] == "REC-CROSS-DATE" for r in res_a_loc))
        res_a_date = reconcile_for_org("ORG-A", reason_filter="DATE_MISMATCH")
        self.assertTrue(any(r["record_id"] == "REC-CROSS-DATE" for r in res_a_date))

        # From ORG-B perspective: both LOCATION_MISMATCH and DATE_MISMATCH
        res_b_loc = reconcile_for_org("ORG-B", reason_filter="LOCATION_MISMATCH")
        self.assertTrue(any(r["record_id"] == "REC-CROSS-DATE" for r in res_b_loc))
        res_b_date = reconcile_for_org("ORG-B", reason_filter="DATE_MISMATCH")
        self.assertTrue(any(r["record_id"] == "REC-CROSS-DATE" for r in res_b_date))

    def test_no_external_location_leakage_in_any_field(self):
        # Strict security test: ensure ORG-B location IDs never appear anywhere in ORG-A responses,
        # and ORG-A location IDs never appear anywhere in ORG-B responses.
        results_a = reconcile_for_org("ORG-A")
        org_b_forbidden_ids = ["LOC-201", "LOC-202"]
        for r in results_a:
            for field, val in r.items():
                val_str = str(val)
                for forbidden in org_b_forbidden_ids:
                    self.assertNotIn(
                        forbidden,
                        val_str,
                        f"Leak detected in ORG-A response! Field '{field}' contains '{forbidden}'"
                    )

        results_b = reconcile_for_org("ORG-B")
        org_a_forbidden_ids = ["LOC-101", "LOC-102", "LOC-103"]
        for r in results_b:
            for field, val in r.items():
                val_str = str(val)
                for forbidden in org_a_forbidden_ids:
                    self.assertNotIn(
                        forbidden,
                        val_str,
                        f"Leak detected in ORG-B response! Field '{field}' contains '{forbidden}'"
                    )

    def test_tenant_isolation_org_a(self):
        # ORG-A must NEVER see records owned exclusively by ORG-B locations
        results = reconcile_for_org("ORG-A")
        org_a_locations = {"LOC-101", "LOC-102", "LOC-103"}
        for r in results:
            self.assertIn(r["location"], org_a_locations)
            self.assertNotIn(r["record_id"], ["REC-1003", "REC-1009", "REC-1019", "REC-1050", "REC-1061"])

    def test_tenant_isolation_org_b(self):
        # ORG-B must NEVER see records owned exclusively by ORG-A locations
        results = reconcile_for_org("ORG-B")
        org_b_locations = {"LOC-201", "LOC-202"}
        for r in results:
            self.assertIn(r["location"], org_b_locations)
            self.assertNotIn(r["record_id"], ["REC-1015", "REC-1027", "REC-1042", "REC-1064", "REC-1088", "REC-1999"])

    def test_invalid_organization_raises_error(self):
        with self.assertRaises(ValueError):
            reconcile_for_org("INVALID_ORG")
        with self.assertRaises(ValueError):
            reconcile_for_org("")

    def test_invalid_reason_filter_raises_error(self):
        with self.assertRaises(ValueError) as ctx:
            reconcile_for_org("ORG-A", reason_filter="INVALID_REASON")
        self.assertIn("Invalid reason filter", str(ctx.exception))

    def test_ascending_sorting_with_none_values(self):
        # None values must consistently appear at the end for ascending sort
        results = reconcile_for_org("ORG-A", sort_field="difference")
        non_none_diffs = [Decimal(r["difference"]) for r in results if r["difference"] is not None]
        self.assertEqual(non_none_diffs, sorted(non_none_diffs))

        # Check that all None values appear strictly AFTER non-None values
        seen_none = False
        for r in results:
            if r["difference"] is None:
                seen_none = True
            elif seen_none:
                self.fail("Found a non-None difference after a None difference in ascending sort!")

    def test_descending_sorting_with_none_values(self):
        # None values must consistently appear at the end for descending sort as well!
        results = reconcile_for_org("ORG-A", sort_field="-difference")
        non_none_diffs = [Decimal(r["difference"]) for r in results if r["difference"] is not None]
        self.assertEqual(non_none_diffs, sorted(non_none_diffs, reverse=True))

        # Check that all None values appear strictly AFTER non-None values
        seen_none = False
        for r in results:
            if r["difference"] is None:
                seen_none = True
            elif seen_none:
                self.fail("Found a non-None difference after a None difference in descending sort!")


from rest_framework.test import APITestCase
from rest_framework import status


class APITenantIsolationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_data")

    def test_api_missing_org_returns_400(self):
        response = self.client.get("/api/disagreements/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Missing required query parameter 'org'", response.data["error"])

    def test_api_invalid_org_returns_400(self):
        response = self.client.get("/api/disagreements/?org=ORG-C")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid organization 'ORG-C'", response.data["error"])

    def test_api_invalid_reason_returns_400(self):
        response = self.client.get("/api/disagreements/?org=ORG-A&reason=INVALID_REASON")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid reason filter 'INVALID_REASON'", response.data["error"])

    def test_api_invalid_sort_returns_400(self):
        response = self.client.get("/api/disagreements/?org=ORG-A&sort=hack_column")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Invalid sort field 'hack_column'", response.data["error"])

    def test_api_org_a_success_and_summary_counts(self):
        response = self.client.get("/api/disagreements/?org=ORG-A")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        self.assertEqual(data["org_id"], "ORG-A")
        self.assertEqual(data["total_disagreements"], 7)
        self.assertEqual(len(data["results"]), 7)

        # Verify summary breakdown matches results
        summary = data["summary"]
        self.assertEqual(summary["MISSING_IN_B"], 1)
        self.assertEqual(summary["ORPHAN_IN_B"], 1)
        self.assertEqual(summary["DUPLICATE_IN_B"], 1)
        self.assertEqual(summary["VALUE_MISMATCH"], 3)
        self.assertEqual(summary["LOCATION_MISMATCH"], 1)
        self.assertEqual(summary["DATE_MISMATCH"], 0)
        self.assertEqual(summary["VOIDED_RECORD"], 0)

        # Verify all locations belong to ORG-A
        org_a_locations = {"LOC-101", "LOC-102", "LOC-103"}
        for item in data["results"]:
            self.assertIn(item["location"], org_a_locations)

    def test_api_org_b_success_and_summary_counts(self):
        response = self.client.get("/api/disagreements/?org=ORG-B")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        self.assertEqual(data["org_id"], "ORG-B")
        self.assertEqual(data["total_disagreements"], 6)
        self.assertEqual(len(data["results"]), 6)

        summary = data["summary"]
        self.assertEqual(summary["MISSING_IN_B"], 1)
        self.assertEqual(summary["VALUE_MISMATCH"], 2)
        self.assertEqual(summary["LOCATION_MISMATCH"], 1)
        self.assertEqual(summary["DATE_MISMATCH"], 1)
        self.assertEqual(summary["VOIDED_RECORD"], 1)

        org_b_locations = {"LOC-201", "LOC-202"}
        for item in data["results"]:
            self.assertIn(item["location"], org_b_locations)

    def test_api_summary_preserved_when_reason_filtered(self):
        # When filtering by reason, summary and total_disagreements must reflect total org state,
        # but results must only contain the filtered reason.
        response = self.client.get("/api/disagreements/?org=ORG-A&reason=VALUE_MISMATCH")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data

        self.assertEqual(data["total_disagreements"], 7)  # Preserved!
        self.assertEqual(data["summary"]["VALUE_MISMATCH"], 3)  # Preserved!
        self.assertEqual(len(data["results"]), 3)  # Filtered!
        for item in data["results"]:
            self.assertEqual(item["reason"], "VALUE_MISMATCH")

    def test_api_sorting_supported_fields(self):
        # Test descending sorting by difference
        response = self.client.get("/api/disagreements/?org=ORG-A&sort=-difference")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]

        diffs = [Decimal(r["difference"]) for r in results if r["difference"] is not None]
        self.assertEqual(diffs, sorted(diffs, reverse=True))

        # Test ascending sorting by difference
        response_asc = self.client.get("/api/disagreements/?org=ORG-A&sort=difference")
        self.assertEqual(response_asc.status_code, status.HTTP_200_OK)
        results_asc = response_asc.data["results"]
        diffs_asc = [Decimal(r["difference"]) for r in results_asc if r["difference"] is not None]
        self.assertEqual(diffs_asc, sorted(diffs_asc))

    def test_api_cross_tenant_rec_1077_masking_org_a(self):
        # ORG-A requesting REC-1077 via HTTP
        response = self.client.get("/api/disagreements/?org=ORG-A&reason=LOCATION_MISMATCH")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        rec_1077 = next(r for r in results if r["record_id"] == "REC-1077")

        self.assertEqual(rec_1077["location"], "LOC-102")
        self.assertIn("[EXTERNAL_LOCATION]", rec_1077["details"])
        # Crucial check: LOC-201 must not appear anywhere in the serialized item
        self.assertNotIn("LOC-201", str(rec_1077))

    def test_api_cross_tenant_rec_1077_masking_org_b(self):
        # ORG-B requesting REC-1077 via HTTP
        response = self.client.get("/api/disagreements/?org=ORG-B&reason=LOCATION_MISMATCH")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        rec_1077 = next(r for r in results if r["record_id"] == "REC-1077")

        self.assertEqual(rec_1077["location"], "LOC-201")
        self.assertIn("[EXTERNAL_LOCATION]", rec_1077["details"])
        # Crucial check: LOC-102 must not appear anywhere in the serialized item
        self.assertNotIn("LOC-102", str(rec_1077))

    def test_api_strict_zero_leakage_in_entire_payload(self):
        # Serialize entire JSON response to string and verify no foreign location IDs exist
        response_a = self.client.get("/api/disagreements/?org=ORG-A")
        payload_a_str = response_a.content.decode("utf-8")
        self.assertNotIn("LOC-201", payload_a_str)
        self.assertNotIn("LOC-202", payload_a_str)

        response_b = self.client.get("/api/disagreements/?org=ORG-B")
        payload_b_str = response_b.content.decode("utf-8")
        self.assertNotIn("LOC-101", payload_b_str)
        self.assertNotIn("LOC-102", payload_b_str)
        self.assertNotIn("LOC-103", payload_b_str)
