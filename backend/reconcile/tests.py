import tempfile
from decimal import Decimal
from pathlib import Path
from django.test import TestCase
from django.core.management import call_command
from django.core.management.base import CommandError
from django.conf import settings
from reconcile.cleaning import clean_reference, clean_monetary_value
from reconcile.models import Location, SystemARecord, SystemBEntry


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
        # Test full import of actual datasets
        call_command("import_data")
        self.assertEqual(Location.objects.count(), 5)
        self.assertEqual(SystemARecord.objects.count(), 120)
        self.assertEqual(SystemBEntry.objects.count(), 121)

    def test_import_command_rollback_on_failure(self):
        # Simulate a scenario with an invalid row in system_a.csv
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # Create valid locations.csv (1 location)
            with open(tmp_path / "locations.csv", "w", encoding="utf-8") as f:
                f.write("location_id,org_id,location_name\nLOC-999,ORG-A,Test Location\n")

            # Create invalid system_a.csv (Row 2 valid, Row 3 has invalid monetary value)
            with open(tmp_path / "system_a.csv", "w", encoding="utf-8") as f:
                f.write(
                    "record_id,location_id,event_date,category_code,actor_id,base_value,adjustment,total_value,state\n"
                    "REC-9001,LOC-999,2026-01-01,CAT-01,USR-01,100.00,10.00,110.00,CONFIRMED\n"
                    "REC-9002,LOC-999,2026-01-01,CAT-01,USR-01,INVALID_MONEY,10.00,110.00,CONFIRMED\n"
                )

            # Create dummy system_b.csv
            with open(tmp_path / "system_b.csv", "w", encoding="utf-8") as f:
                f.write(
                    "entry_id,record_ref,location_id,recorded_on,value,label\n"
                    "ENT/9001,REC-9001,LOC-999,2026-01-01,110.00,Test\n"
                )

            # Executing import_data must fail and raise CommandError
            with self.assertRaises(CommandError) as ctx:
                call_command("import_data", datasets_dir=str(tmp_path))

            error_msg = str(ctx.exception)
            # Verify exact file and row number in error message
            self.assertIn("system_a.csv", error_msg)
            self.assertIn("Row 3", error_msg)
            self.assertIn("INVALID_MONEY", error_msg)

            # Verify complete rollback: No locations or records from this batch were saved!
            self.assertFalse(Location.objects.filter(location_id="LOC-999").exists())
            self.assertFalse(SystemARecord.objects.filter(record_id="REC-9001").exists())
            self.assertFalse(SystemBEntry.objects.filter(entry_id="ENT/9001").exists())
