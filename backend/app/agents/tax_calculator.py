import logging
from typing import Dict, Any
from langchain_core.messages import AIMessage
from app.agents.state import TaxAdvisorState
from app.utils.tax_calculator import calculate_tax

logger = logging.getLogger(__name__)

def tax_calculation_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Computes tax using the current user profile state.
    Formulates a summary response to display to the user.
    """
    logger.info("Running Tax Calculation Agent...")
    
    profile = state.get("user_profile", {})
    if not profile or profile.get("gross_salary", 0.0) == 0.0:
        msg = (
            "I noticed that your gross salary is currently set to Rs. 0. "
            "Please provide your gross annual salary or upload your Form 16/salary slip so I can compute your tax liability accurately!"
        )
        return {
            "messages": [AIMessage(content=msg, name="TaxCalculator")],
            "next_agent": "supervisor"
        }
        
    # Run mathematical calculation
    calc_results = calculate_tax(profile)
    
    # Generate human-readable summary
    gross = calc_results["user_profile"]["gross_salary"]
    other = calc_results["user_profile"]["other_income"]
    
    old_net = calc_results["old_regime"]["total_tax"]
    new_net = calc_results["new_regime"]["total_tax"]
    
    recommended = calc_results["recommended_regime"]
    diff = calc_results["difference"]
    
    summary_msg = f"### 📊 Tax Regime Comparison (FY 2025-26)\n\n"
    summary_msg += f"Based on your profile (Gross Salary: **₹{gross:,.2f}**, Other Income: **₹{other:,.2f}**):\n\n"
    summary_msg += f"| Calculation | Old Tax Regime | New Tax Regime (Default) |\n"
    summary_msg += f"| :--- | :--- | :--- |\n"
    summary_msg += f"| **Gross Income** | ₹{calc_results['old_regime']['gross_income']:,.2f} | ₹{calc_results['new_regime']['gross_income']:,.2f} |\n"
    summary_msg += f"| **Std. Deduction** | ₹{calc_results['old_regime']['standard_deduction']:,.2f} | ₹{calc_results['new_regime']['standard_deduction']:,.2f} |\n"
    summary_msg += f"| **Exemptions & Deductions** | ₹{calc_results['old_regime']['exemptions_and_deductions']:,.2f} | ₹{calc_results['new_regime']['exemptions_and_deductions']:,.2f} |\n"
    summary_msg += f"| **Taxable Income** | ₹{calc_results['old_regime']['taxable_income']:,.2f} | ₹{calc_results['new_regime']['taxable_income']:,.2f} |\n"
    summary_msg += f"| **Raw Tax** | ₹{calc_results['old_regime']['raw_tax']:,.2f} | ₹{calc_results['new_regime']['raw_tax']:,.2f} |\n"
    summary_msg += f"| **Rebate (Sec 87A)** | -₹{calc_results['old_regime']['rebate_87a']:,.2f} | -₹{calc_results['new_regime']['rebate_87a']:,.2f} |\n"
    if calc_results['new_regime']['marginal_relief'] > 0:
        summary_msg += f"| **Marginal Relief** | - | -₹{calc_results['new_regime']['marginal_relief']:,.2f} |\n"
    summary_msg += f"| **Cess (4%)** | ₹{calc_results['old_regime']['cess']:,.2f} | ₹{calc_results['new_regime']['cess']:,.2f} |\n"
    summary_msg += f"| **Total Tax Payable** | **₹{old_net:,.2f}** | **₹{new_net:,.2f}** |\n\n"
    
    if diff > 0:
        summary_msg += f"👉 **Recommendation:** The **{recommended}** saves you **₹{diff:,.2f}**!\n"
    else:
        summary_msg += f"👉 **Recommendation:** Both regimes yield the same tax liability (**₹{old_net:,.2f}**).\n"
        
    return {
        "tax_calculations": calc_results,
        "messages": [AIMessage(content=summary_msg, name="TaxCalculator")],
        "next_agent": "supervisor"
    }
