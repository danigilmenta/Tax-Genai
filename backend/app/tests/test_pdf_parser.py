"""
PDF Parser Regex Tests for the AI Tax Advisor.

Tests cover the regex pattern matching logic used to extract
financial parameters from Form 16 and salary slip documents.
"""

import unittest
import sys
import os

# Ensure backend directory is in the path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from app.utils.pdf_parser import clean_amount


class TestCleanAmount(unittest.TestCase):
    """Tests for the clean_amount helper function."""
    
    def test_plain_number(self):
        """Plain number string should convert correctly."""
        self.assertEqual(clean_amount("150000"), 150000.0)
    
    def test_comma_formatted(self):
        """Indian comma-formatted number should be cleaned."""
        self.assertEqual(clean_amount("1,50,000"), 150000.0)
    
    def test_rupee_symbol(self):
        """₹ symbol should be stripped."""
        self.assertEqual(clean_amount("₹1,50,000"), 150000.0)
    
    def test_rs_prefix(self):
        """Rs prefix should be stripped."""
        self.assertEqual(clean_amount("Rs 2,00,000"), 200000.0)
    
    def test_decimal_number(self):
        """Decimal amounts should be preserved."""
        self.assertEqual(clean_amount("1234.56"), 1234.56)
    
    def test_empty_string(self):
        """Empty string should return 0.0."""
        self.assertEqual(clean_amount(""), 0.0)
    
    def test_none_input(self):
        """None input should return 0.0."""
        self.assertEqual(clean_amount(None), 0.0)
    
    def test_non_numeric_string(self):
        """Non-numeric string should return 0.0."""
        self.assertEqual(clean_amount("not a number"), 0.0)
    
    def test_whitespace_and_symbols(self):
        """String with extra whitespace and symbols should be cleaned."""
        self.assertEqual(clean_amount("  Rs  1,50,000  "), 150000.0)
    
    def test_with_dashes(self):
        """Dashes should be stripped."""
        self.assertEqual(clean_amount("- 50000"), 50000.0)


class TestRegexPatterns(unittest.TestCase):
    """Tests for the regex-based field extraction patterns via simulated text."""
    
    def _find_match(self, patterns, text):
        """Helper to run the same find_match logic as pdf_parser."""
        import re
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                for val in matches:
                    cleaned = clean_amount(val)
                    if cleaned > 0:
                        return cleaned
        return 0.0
    
    def test_gross_salary_pattern_standard(self):
        """Regex should match 'Gross Salary' followed by amount."""
        patterns = [
            r'(?:gross\s+salary|salary\s+u/s\s+17\(1\)|total\s+gross\s+pay|gross\s+earnings|gross\s+pay)\D*?([\d,]+\.?\d*)',
        ]
        text = "Gross Salary    Rs. 15,00,000"
        self.assertEqual(self._find_match(patterns, text), 1500000.0)
    
    def test_gross_salary_pattern_section_17(self):
        """Regex should match 'Salary u/s 17(1)' pattern from Form 16."""
        patterns = [
            r'(?:gross\s+salary|salary\s+u/s\s+17\(1\)|total\s+gross\s+pay|gross\s+earnings|gross\s+pay)\D*?([\d,]+\.?\d*)',
        ]
        text = "Salary u/s 17(1) : 12,50,000"
        self.assertEqual(self._find_match(patterns, text), 1250000.0)
    
    def test_hra_pattern(self):
        """Regex should match 'HRA' or 'House Rent Allowance'."""
        patterns = [
            r'(?:hra|house\s+rent\s+allowance|allowance\s+u/s\s+10\(13a\)|10\(13a\))\D*?([\d,]+\.?\d*)',
        ]
        text = "House Rent Allowance   2,40,000"
        self.assertEqual(self._find_match(patterns, text), 240000.0)
    
    def test_80c_pattern(self):
        """Regex should match Section 80C deduction references."""
        patterns = [
            r'(?:80c|section\s+80c|deduction\s+u/s\s+80c|provident\s+fund|epf|ppf|elss|lic)\D*?([\d,]+\.?\d*)',
        ]
        text = "Deduction u/s 80C: 1,50,000"
        self.assertEqual(self._find_match(patterns, text), 150000.0)
    
    def test_80d_pattern(self):
        """Regex should match Section 80D health insurance references."""
        patterns = [
            r'(?:80d|section\s+80d|mediclaim|health\s+insurance|medical\s+premium)\D*?([\d,]+\.?\d*)',
        ]
        text = "Section 80D (Mediclaim premium)  25,000"
        self.assertEqual(self._find_match(patterns, text), 25000.0)
    
    def test_80ccd_1b_pattern(self):
        """Regex should match Section 80CCD(1B) NPS voluntary references."""
        patterns = [
            r'(?:80ccd\(1b\)|section\s+80ccd\(1b\)|nps\s+voluntary|voluntary\s+nps)\D*?([\d,]+\.?\d*)',
        ]
        text = "Voluntary NPS contribution : 50,000"
        self.assertEqual(self._find_match(patterns, text), 50000.0)
    
    def test_80ccd_2_pattern(self):
        """Regex should match Section 80CCD(2) employer NPS references."""
        patterns = [
            r'(?:80ccd\(2\)|section\s+80ccd\(2\)|employer\s+nps|nps\s+employer)\D*?([\d,]+\.?\d*)',
        ]
        text = "Employer NPS contribution: 75,000"
        self.assertEqual(self._find_match(patterns, text), 75000.0)
    
    def test_24b_pattern(self):
        """Regex should match Section 24(b) home loan interest."""
        patterns = [
            r'(?:interest\s+on\s+housing\s+loan|interest\s+on\s+borrowed\s+capital|housing\s+loan\s+interest|section\s+24|24\(b\)|24b)\D*?([\d,]+\.?\d*)',
        ]
        text = "Interest on Housing Loan  2,00,000"
        self.assertEqual(self._find_match(patterns, text), 200000.0)
    
    def test_rent_paid_pattern(self):
        """Regex should match 'rent paid' patterns."""
        patterns = [
            r'(?:rent\s+paid|monthly\s+rent|house\s+rent\s+paid)\D*?([\d,]+\.?\d*)',
        ]
        text = "Rent Paid during the year: 1,80,000"
        self.assertEqual(self._find_match(patterns, text), 180000.0)
    
    def test_no_match_returns_zero(self):
        """Regex should return 0.0 when no pattern matches."""
        patterns = [
            r'(?:gross\s+salary)\D*?([\d,]+\.?\d*)',
        ]
        text = "This text has no salary information."
        self.assertEqual(self._find_match(patterns, text), 0.0)


if __name__ == "__main__":
    unittest.main()
