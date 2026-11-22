from decimal import Decimal
from django.test import TestCase
from reconcile.cleaning import clean_reference, clean_monetary_value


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
