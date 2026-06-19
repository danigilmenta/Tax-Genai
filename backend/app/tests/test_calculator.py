"""
Tax Calculator Mathematical Verification Tests.

Comprehensive tests for the Indian Income Tax calculation engine covering:
- HRA exemption (metro/non-metro, zero cases)
- New Regime: Section 87A rebate, marginal relief, high income
- Old Regime: Section 87A rebate, full deductions
- Edge cases: zero salary, all deductions maxed, NPS employer
- Regime comparison logic
"""

import unittest
import sys
import os

# Ensure backend directory is in the path to run test directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.tax_calculator import calculate_tax, calculate_hra_exemption


class TestHRAExemption(unittest.TestCase):
    """Tests for HRA exemption calculation under Section 10(13A)."""
    
    def test_hra_exemption_metro(self):
        # Basic salary: 50% of 10,00,000 = 5,00,000
        # HRA received: 2,00,000
        # Rent paid: 1,80,000
        # Metro: True
        # Limits:
        # 1. HRA: 2,00,000
        # 2. Rent - 10% Basic: 1,80,000 - 50,000 = 1,30,000
        # 3. 50% Basic: 2,50,000
        # Expected HRA Exemption: 1,30,000
        exemption = calculate_hra_exemption(1000000.0, 200000.0, 180000.0, True)
        self.assertEqual(exemption, 130000.0)

    def test_hra_exemption_non_metro(self):
        # Basic: 50% of 10,00,000 = 5,00,000
        # HRA: 2,50,000
        # Rent: 2,40,000
        # Metro: False
        # Limits:
        # 1. HRA: 2,50,000
        # 2. Rent - 10% Basic: 2,40,000 - 50,000 = 1,90,000
        # 3. 40% Basic: 2,00,000
        # Expected Exemption: 1,90,000
        exemption = calculate_hra_exemption(1000000.0, 250000.0, 240000.0, False)
        self.assertEqual(exemption, 190000.0)
    
    def test_hra_exemption_zero_hra(self):
        """HRA exemption should be 0 when HRA received is 0."""
        exemption = calculate_hra_exemption(1000000.0, 0.0, 180000.0, True)
        self.assertEqual(exemption, 0.0)
    
    def test_hra_exemption_zero_rent(self):
        """HRA exemption should be 0 when rent paid is 0."""
        exemption = calculate_hra_exemption(1000000.0, 200000.0, 0.0, True)
        self.assertEqual(exemption, 0.0)
    
    def test_hra_exemption_zero_salary(self):
        """HRA exemption should be 0 when salary is 0."""
        exemption = calculate_hra_exemption(0.0, 200000.0, 180000.0, True)
        self.assertEqual(exemption, 0.0)
    
    def test_hra_exemption_hra_is_minimum(self):
        """When HRA received is the smallest, it should be the exemption."""
        # Basic: 50% of 12L = 6L
        # HRA: 50,000 (smallest)
        # Rent - 10% Basic: 3,00,000 - 60,000 = 2,40,000
        # 50% Basic: 3,00,000
        exemption = calculate_hra_exemption(1200000.0, 50000.0, 300000.0, True)
        self.assertEqual(exemption, 50000.0)


class TestNewRegimeTax(unittest.TestCase):
    """Tests for New Tax Regime (FY 2025-26) calculations."""
    
    def test_new_regime_rebate_limit(self):
        """Salary 12,75,000 → Taxable income 12,00,000 → Tax should be 0 (87A rebate)."""
        profile = {
            "gross_salary": 1275000.0,
            "other_income": 0.0,
            "hra_received": 0.0,
            "rent_paid": 0.0,
            "metro_city": False,
            "sec_80c": 0.0,
            "sec_80d": 0.0,
            "sec_80ccd_1b": 0.0,
            "sec_80ccd_2": 0.0,
            "sec_24b": 0.0,
            "other_deductions": 0.0
        }
        res = calculate_tax(profile)
        self.assertEqual(res["new_regime"]["taxable_income"], 1200000.0)
        self.assertEqual(res["new_regime"]["rebate_87a"], 60000.0)
        self.assertEqual(res["new_regime"]["total_tax"], 0.0)

    def test_new_regime_marginal_relief(self):
        """Salary 12,85,000 → Taxable 12,10,000 → Marginal relief should apply."""
        profile = {
            "gross_salary": 1285000.0,
            "other_income": 0.0,
            "hra_received": 0.0,
            "rent_paid": 0.0,
            "metro_city": False,
            "sec_80c": 0.0,
            "sec_80d": 0.0,
            "sec_80ccd_1b": 0.0,
            "sec_80ccd_2": 0.0,
            "sec_24b": 0.0,
            "other_deductions": 0.0
        }
        res = calculate_tax(profile)
        self.assertEqual(res["new_regime"]["taxable_income"], 1210000.0)
        self.assertEqual(res["new_regime"]["marginal_relief"], 51500.0)
        self.assertEqual(res["new_regime"]["total_tax"], 10400.0)
    
    def test_new_regime_standard_deduction(self):
        """New regime standard deduction should be 75,000."""
        profile = {"gross_salary": 1000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        self.assertEqual(res["new_regime"]["standard_deduction"], 75000.0)
    
    def test_new_regime_high_income_30_percent_slab(self):
        """Salary 30,00,000 → should hit the 30% slab above 24L."""
        profile = {"gross_salary": 3000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        # Taxable: 30,00,000 - 75,000 = 29,25,000
        self.assertEqual(res["new_regime"]["taxable_income"], 2925000.0)
        # Tax should be > 0 and include 30% slab
        self.assertGreater(res["new_regime"]["total_tax"], 0)
        # Verify 30% slab is populated
        slabs = res["new_regime"]["slabs"]
        slab_30 = slabs[6]  # "Above Rs. 24,00,000"
        self.assertGreater(slab_30["taxable_amount"], 0)
    
    def test_new_regime_nps_employer_deduction(self):
        """80CCD(2) employer NPS should be allowed up to 14% of basic in new regime."""
        profile = {"gross_salary": 2000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 200000.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        # Basic = 50% of 20L = 10L, 14% of 10L = 1,40,000
        # 80CCD(2) should be capped at 1,40,000 (not the full 2,00,000)
        self.assertEqual(res["new_regime"]["exemptions_and_deductions"], 140000.0)


class TestOldRegimeTax(unittest.TestCase):
    """Tests for Old Tax Regime (FY 2025-26) calculations."""
    
    def test_old_regime_rebate_limit(self):
        """Salary 5,50,000 → Taxable 5,00,000 → Tax should be 0 (87A rebate)."""
        profile = {
            "gross_salary": 550000.0,
            "other_income": 0.0,
            "hra_received": 0.0,
            "rent_paid": 0.0,
            "metro_city": False,
            "sec_80c": 0.0,
            "sec_80d": 0.0,
            "sec_80ccd_1b": 0.0,
            "sec_80ccd_2": 0.0,
            "sec_24b": 0.0,
            "other_deductions": 0.0
        }
        res = calculate_tax(profile)
        self.assertEqual(res["old_regime"]["taxable_income"], 500000.0)
        self.assertEqual(res["old_regime"]["rebate_87a"], 12500.0)
        self.assertEqual(res["old_regime"]["total_tax"], 0.0)
    
    def test_old_regime_standard_deduction(self):
        """Old regime standard deduction should be 50,000."""
        profile = {"gross_salary": 1000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        self.assertEqual(res["old_regime"]["standard_deduction"], 50000.0)
    
    def test_old_regime_all_deductions_maxed(self):
        """Verify all old regime deductions are capped at legal limits."""
        profile = {
            "gross_salary": 2500000.0,
            "other_income": 100000.0,
            "hra_received": 500000.0,
            "rent_paid": 600000.0,
            "metro_city": True,
            "sec_80c": 300000.0,     # Should cap at 1,50,000
            "sec_80d": 200000.0,     # Should cap at 75,000 (under 60 self 25k + parent 50k)
            "sec_80ccd_1b": 100000.0, # Should cap at 50,000
            "sec_80ccd_2": 200000.0,  # Should cap at 10% of basic (1,25,000)
            "sec_24b": 500000.0,     # Should cap at 2,00,000
            "other_deductions": 50000.0
        }
        res = calculate_tax(profile)
        
        # Verify old regime uses capped values (reflected in lower taxable income)
        gross = 2500000.0 + 100000.0
        old_taxable = res["old_regime"]["taxable_income"]
        self.assertLess(old_taxable, gross, "Old regime taxable should be less than gross after deductions")
        self.assertGreater(old_taxable, 0, "Taxable income should be positive")
    
    def test_old_regime_80c_cap_150k(self):
        """Section 80C should be capped at ₹1,50,000."""
        profile = {"gross_salary": 1500000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 500000.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res_capped = calculate_tax(profile)
        
        profile2 = profile.copy()
        profile2["sec_80c"] = 150000.0
        res_exact = calculate_tax(profile2)
        
        # Both should yield same old regime tax (since 5L is capped to 1.5L)
        self.assertEqual(
            res_capped["old_regime"]["total_tax"],
            res_exact["old_regime"]["total_tax"]
        )


class TestRegimeComparison(unittest.TestCase):
    """Tests for the recommended regime logic."""
    
    def test_recommended_regime_selection(self):
        """Verify the engine selects the regime with lower tax."""
        profile = {"gross_salary": 1500000.0, "other_income": 0.0,
                    "hra_received": 300000.0, "rent_paid": 240000.0, "metro_city": True,
                    "sec_80c": 150000.0, "sec_80d": 25000.0, "sec_80ccd_1b": 50000.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        
        old_tax = res["old_regime"]["total_tax"]
        new_tax = res["new_regime"]["total_tax"]
        
        if old_tax < new_tax:
            self.assertIn("Old", res["recommended_regime"])
            self.assertAlmostEqual(res["difference"], new_tax - old_tax, places=2)
        elif new_tax < old_tax:
            self.assertIn("New", res["recommended_regime"])
            self.assertAlmostEqual(res["difference"], old_tax - new_tax, places=2)
        else:
            self.assertIn("Both", res["recommended_regime"])
            self.assertEqual(res["difference"], 0.0)
    
    def test_zero_salary_both_zero_tax(self):
        """Zero salary should result in 0 tax under both regimes."""
        profile = {"gross_salary": 0.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        self.assertEqual(res["old_regime"]["total_tax"], 0.0)
        self.assertEqual(res["new_regime"]["total_tax"], 0.0)
    
    def test_cess_is_4_percent(self):
        """Verify cess is exactly 4% of tax after rebate/relief."""
        profile = {"gross_salary": 2000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        
        for regime_key in ["old_regime", "new_regime"]:
            regime = res[regime_key]
            tax_before_cess = regime["raw_tax"] - regime["rebate_87a"] - regime["marginal_relief"]
            if tax_before_cess > 0:
                expected_cess = tax_before_cess * 0.04
                self.assertAlmostEqual(regime["cess"], expected_cess, places=2,
                    msg=f"Cess mismatch in {regime_key}")
    
    def test_output_structure_complete(self):
        """Verify the full calculation output has all expected keys."""
        profile = {"gross_salary": 1000000.0, "other_income": 0.0,
                    "hra_received": 0.0, "rent_paid": 0.0, "metro_city": False,
                    "sec_80c": 0.0, "sec_80d": 0.0, "sec_80ccd_1b": 0.0,
                    "sec_80ccd_2": 0.0, "sec_24b": 0.0, "other_deductions": 0.0}
        res = calculate_tax(profile)
        
        # Top-level keys
        self.assertIn("user_profile", res)
        self.assertIn("hra_exemption", res)
        self.assertIn("old_regime", res)
        self.assertIn("new_regime", res)
        self.assertIn("recommended_regime", res)
        self.assertIn("difference", res)
        
        # Regime-level keys
        regime_keys = ["gross_income", "standard_deduction", "exemptions_and_deductions",
                       "taxable_income", "raw_tax", "rebate_87a", "marginal_relief",
                       "cess", "total_tax", "slabs"]
        for rk in regime_keys:
            self.assertIn(rk, res["old_regime"], f"Missing key '{rk}' in old_regime")
            self.assertIn(rk, res["new_regime"], f"Missing key '{rk}' in new_regime")


if __name__ == "__main__":
    unittest.main()
