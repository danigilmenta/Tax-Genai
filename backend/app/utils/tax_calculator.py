from typing import Dict, Any, List

def calculate_hra_exemption(gross_salary: float, hra_received: float, rent_paid: float, metro_city: bool) -> float:
    """
    Calculates the House Rent Allowance (HRA) exemption under Section 10(13A) of the Income Tax Act.
    Assumes Basic Salary is 50% of the Gross Salary.
    """
    if hra_received <= 0 or rent_paid <= 0:
        return 0.0
        
    basic_salary = gross_salary * 0.50
    
    # 1. Actual HRA received
    option1 = hra_received
    
    # 2. Rent paid minus 10% of basic salary
    option2 = max(0.0, rent_paid - (0.10 * basic_salary))
    
    # 3. 50% of basic salary for metro cities, 40% for non-metro
    percentage = 0.50 if metro_city else 0.40
    option3 = basic_salary * percentage
    
    return float(min(option1, option2, option3))

def calculate_new_regime_tax(taxable_income: float) -> Dict[str, Any]:
    """
    Calculates tax under the New Tax Regime (FY 2025-26 / AY 2026-27).
    Slabs:
      - Up to 4,00,000: Nil
      - 4,00,001 to 8,00,000: 5%
      - 8,00,001 to 12,00,000: 10%
      - 12,00,001 to 16,00,000: 15%
      - 16,00,001 to 20,00,000: 20%
      - 20,00,001 to 24,00,000: 25%
      - Above 24,00,000: 30%
    
    Section 87A Rebate:
      - If taxable income <= 12,00,000, 100% rebate (max Rs. 60,000)
    
    Marginal Relief:
      - If taxable income > 12,00,000, tax is capped at the excess income above 12,00,000.
    """
    # Initialize slabs breakdown
    slabs = [
        {"slab": "Up to Rs. 4,00,000", "rate": "Nil", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 4,00,001 to Rs. 8,00,000", "rate": "5%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 8,00,001 to Rs. 12,00,000", "rate": "10%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 12,00,001 to Rs. 16,00,000", "rate": "15%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 16,00,001 to Rs. 20,00,000", "rate": "20%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 20,00,001 to Rs. 24,00,000", "rate": "25%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Above Rs. 24,00,000", "rate": "30%", "taxable_amount": 0.0, "tax_amount": 0.0},
    ]

    income = max(0.0, taxable_income)
    raw_tax = 0.0
    
    # Slab 1: Up to 4L
    amount_in_slab = min(income, 400000.0)
    slabs[0]["taxable_amount"] = amount_in_slab
    slabs[0]["tax_amount"] = 0.0
    
    # Slab 2: 4L to 8L
    if income > 400000.0:
        amount_in_slab = min(income - 400000.0, 400000.0)
        tax_in_slab = amount_in_slab * 0.05
        raw_tax += tax_in_slab
        slabs[1]["taxable_amount"] = amount_in_slab
        slabs[1]["tax_amount"] = tax_in_slab
        
    # Slab 3: 8L to 12L
    if income > 800000.0:
        amount_in_slab = min(income - 800000.0, 400000.0)
        tax_in_slab = amount_in_slab * 0.10
        raw_tax += tax_in_slab
        slabs[2]["taxable_amount"] = amount_in_slab
        slabs[2]["tax_amount"] = tax_in_slab
        
    # Slab 4: 12L to 16L
    if income > 1200000.0:
        amount_in_slab = min(income - 1200000.0, 400000.0)
        tax_in_slab = amount_in_slab * 0.15
        raw_tax += tax_in_slab
        slabs[3]["taxable_amount"] = amount_in_slab
        slabs[3]["tax_amount"] = tax_in_slab

    # Slab 5: 16L to 20L
    if income > 1600000.0:
        amount_in_slab = min(income - 1600000.0, 400000.0)
        tax_in_slab = amount_in_slab * 0.20
        raw_tax += tax_in_slab
        slabs[4]["taxable_amount"] = amount_in_slab
        slabs[4]["tax_amount"] = tax_in_slab

    # Slab 6: 20L to 24L
    if income > 2000000.0:
        amount_in_slab = min(income - 2000000.0, 400000.0)
        tax_in_slab = amount_in_slab * 0.25
        raw_tax += tax_in_slab
        slabs[5]["taxable_amount"] = amount_in_slab
        slabs[5]["tax_amount"] = tax_in_slab

    # Slab 7: Above 24L
    if income > 2400000.0:
        amount_in_slab = income - 2400000.0
        tax_in_slab = amount_in_slab * 0.30
        raw_tax += tax_in_slab
        slabs[6]["taxable_amount"] = amount_in_slab
        slabs[6]["tax_amount"] = tax_in_slab

    # Calculate Rebate under Section 87A
    rebate_87a = 0.0
    marginal_relief = 0.0
    tax_after_relief = raw_tax
    
    if income <= 1200000.0:
        rebate_87a = raw_tax  # fully rebate up to 60k
        tax_after_relief = 0.0
    else:
        # Check for Marginal Relief
        # Tax payable should not exceed excess of income over 12,00,000
        excess_income = income - 1200000.0
        if raw_tax > excess_income:
            marginal_relief = raw_tax - excess_income
            tax_after_relief = excess_income
            
    # Calculate Cess (4%)
    cess = tax_after_relief * 0.04
    total_tax = tax_after_relief + cess
    
    return {
        "raw_tax": float(raw_tax),
        "rebate_87a": float(rebate_87a),
        "marginal_relief": float(marginal_relief),
        "cess": float(cess),
        "total_tax": float(total_tax),
        "slabs": slabs
    }

def calculate_old_regime_tax(taxable_income: float) -> Dict[str, Any]:
    """
    Calculates tax under the Old Tax Regime (FY 2025-26 / AY 2026-27).
    Slabs (Resident individual under 60):
      - Up to 2,50,000: Nil
      - 2,50,001 to 5,00,000: 5%
      - 5,00,001 to 10,00,000: 20%
      - Above 10,00,000: 30%
    
    Section 87A Rebate:
      - If taxable income <= 5,00,000, 100% rebate (max Rs. 12,500)
    """
    slabs = [
        {"slab": "Up to Rs. 2,50,000", "rate": "Nil", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 2,50,001 to Rs. 5,00,000", "rate": "5%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Rs. 5,00,001 to Rs. 10,00,000", "rate": "20%", "taxable_amount": 0.0, "tax_amount": 0.0},
        {"slab": "Above Rs. 10,00,000", "rate": "30%", "taxable_amount": 0.0, "tax_amount": 0.0},
    ]

    income = max(0.0, taxable_income)
    raw_tax = 0.0

    # Slab 1: Up to 2.5L
    amount_in_slab = min(income, 250000.0)
    slabs[0]["taxable_amount"] = amount_in_slab
    slabs[0]["tax_amount"] = 0.0

    # Slab 2: 2.5L to 5L
    if income > 250000.0:
        amount_in_slab = min(income - 250000.0, 250000.0)
        tax_in_slab = amount_in_slab * 0.05
        raw_tax += tax_in_slab
        slabs[1]["taxable_amount"] = amount_in_slab
        slabs[1]["tax_amount"] = tax_in_slab

    # Slab 3: 5L to 10L
    if income > 500000.0:
        amount_in_slab = min(income - 500000.0, 500000.0)
        tax_in_slab = amount_in_slab * 0.20
        raw_tax += tax_in_slab
        slabs[2]["taxable_amount"] = amount_in_slab
        slabs[2]["tax_amount"] = tax_in_slab

    # Slab 4: Above 10L
    if income > 1000000.0:
        amount_in_slab = income - 1000000.0
        tax_in_slab = amount_in_slab * 0.30
        raw_tax += tax_in_slab
        slabs[3]["taxable_amount"] = amount_in_slab
        slabs[3]["tax_amount"] = tax_in_slab

    # Rebate under Section 87A
    rebate_87a = 0.0
    tax_after_rebate = raw_tax
    if income <= 500000.0:
        rebate_87a = raw_tax  # max Rs. 12,500
        tax_after_rebate = 0.0

    # Calculate Cess (4%)
    cess = tax_after_rebate * 0.04
    total_tax = tax_after_rebate + cess

    return {
        "raw_tax": float(raw_tax),
        "rebate_87a": float(rebate_87a),
        "marginal_relief": 0.0,
        "cess": float(cess),
        "total_tax": float(total_tax),
        "slabs": slabs
    }

def calculate_tax(profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Runs the full calculation comparing Old and New regimes.
    Profile dictionary format matches schemas.TaxProfileBase.
    """
    gross_salary = profile.get("gross_salary", 0.0)
    other_income = profile.get("other_income", 0.0)
    hra_received = profile.get("hra_received", 0.0)
    rent_paid = profile.get("rent_paid", 0.0)
    metro_city = profile.get("metro_city", False)
    
    basic_salary = gross_salary * 0.50
    
    # Calculate HRA Exemption (only applicable to Old Regime)
    hra_exemption = calculate_hra_exemption(gross_salary, hra_received, rent_paid, metro_city)
    
    # --- OLD REGIME ---
    old_std_deduction = 50000.0 if gross_salary > 0 else 0.0
    
    # Deductions cap limits
    sec_80c_val = min(profile.get("sec_80c", 0.0), 150000.0)
    
    # 80D limits: max 25k (self/family) + max 50k (senior parents) = 75k standard, let's limit self to 50k if senior
    age_group = profile.get("age_group", "under_60")
    max_self_80d = 50000.0 if age_group in ("senior", "super_senior") else 25000.0
    # Allow parent 80D max 50k, so overall cap 100k
    sec_80d_val = min(profile.get("sec_80d", 0.0), max_self_80d + 50000.0)
    
    sec_80ccd_1b_val = min(profile.get("sec_80ccd_1b", 0.0), 50000.0)
    
    # Employer NPS 80CCD(2): limit 10% of basic in Old regime
    max_80ccd2_old = basic_salary * 0.10
    sec_80ccd_2_old = min(profile.get("sec_80ccd_2", 0.0), max_80ccd2_old)
    
    sec_24b_val = min(profile.get("sec_24b", 0.0), 200000.0)
    other_deductions = profile.get("other_deductions", 0.0)
    
    total_old_deductions = (
        old_std_deduction + 
        hra_exemption + 
        sec_80c_val + 
        sec_80d_val + 
        sec_80ccd_1b_val + 
        sec_80ccd_2_old + 
        sec_24b_val + 
        other_deductions
    )
    
    old_gross = gross_salary + other_income
    old_taxable_income = max(0.0, old_gross - total_old_deductions)
    old_tax_details = calculate_old_regime_tax(old_taxable_income)
    
    # --- NEW REGIME ---
    new_std_deduction = 75000.0 if gross_salary > 0 else 0.0
    
    # Employer NPS 80CCD(2): limit 14% of basic in New regime
    max_80ccd2_new = basic_salary * 0.14
    sec_80ccd_2_new = min(profile.get("sec_80ccd_2", 0.0), max_80ccd2_new)
    
    total_new_deductions = new_std_deduction + sec_80ccd_2_new
    
    new_gross = gross_salary + other_income
    new_taxable_income = max(0.0, new_gross - total_new_deductions)
    new_tax_details = calculate_new_regime_tax(new_taxable_income)
    
    # --- COMPARISON ---
    old_total = old_tax_details["total_tax"]
    new_total = new_tax_details["total_tax"]
    
    if old_total < new_total:
        recommended_regime = "Old Tax Regime"
        difference = new_total - old_total
    elif new_total < old_total:
        recommended_regime = "New Tax Regime"
        difference = old_total - new_total
    else:
        recommended_regime = "Both Regimes yield the same tax"
        difference = 0.0
        
    return {
        "user_profile": profile,
        "hra_exemption": float(hra_exemption),
        "old_regime": {
            "gross_income": float(old_gross),
            "standard_deduction": float(old_std_deduction),
            "exemptions_and_deductions": float(total_old_deductions - old_std_deduction),
            "taxable_income": float(old_taxable_income),
            "raw_tax": old_tax_details["raw_tax"],
            "rebate_87a": old_tax_details["rebate_87a"],
            "marginal_relief": old_tax_details["marginal_relief"],
            "cess": old_tax_details["cess"],
            "total_tax": old_total,
            "slabs": old_tax_details["slabs"]
        },
        "new_regime": {
            "gross_income": float(new_gross),
            "standard_deduction": float(new_std_deduction),
            "exemptions_and_deductions": float(sec_80ccd_2_new),
            "taxable_income": float(new_taxable_income),
            "raw_tax": new_tax_details["raw_tax"],
            "rebate_87a": new_tax_details["rebate_87a"],
            "marginal_relief": new_tax_details["marginal_relief"],
            "cess": new_tax_details["cess"],
            "total_tax": new_total,
            "slabs": new_tax_details["slabs"]
        },
        "recommended_regime": recommended_regime,
        "difference": float(difference)
    }
