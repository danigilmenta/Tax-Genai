import logging
import json
from typing import Dict, Any, List
from app.utils.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage
from pydantic import BaseModel, Field
from app.agents.state import TaxAdvisorState
from app.utils.observability import build_trace_config

logger = logging.getLogger(__name__)

# Structured representation of a tax saving recommendation
class TaxSavingAction(BaseModel):
    section: str = Field(description="The Income Tax Section (e.g., Section 80C, Section 80D, Section 80CCD(2), Section 24b)")
    description: str = Field(description="Detailed explanation of the investment or exemption action.")
    current_amount: float = Field(description="The user's current declared amount under this section.")
    recommended_amount: float = Field(description="The suggested target amount (complying with legal limits).")
    potential_savings: float = Field(description="Estimated tax savings if this recommendation is fully implemented (INR).")

class RecommendationsList(BaseModel):
    actions: List[TaxSavingAction] = Field(description="A list of specific, actionable tax saving recommendations.")
    general_summary: str = Field(description="A brief narrative summary of the overall strategy for this taxpayer.")

def tax_saving_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Formulates tax-saving recommendations by analyzing user profile,
    current calculations, and RAG context.
    """
    logger.info("Running Tax Saving Recommendation Agent...")
    
    profile = state.get("user_profile", {})
    calculations = state.get("tax_calculations", {})
    context = state.get("retrieved_context", "")
    user_id = state.get("user_id")
    session_id = state.get("session_id", "")
    
    if not calculations and profile and profile.get("gross_salary", 0.0) > 0.0:
        try:
            from app.utils.tax_calculator import calculate_tax
            calculations = calculate_tax(profile)
        except Exception as ex:
            logger.error(f"Failed to calculate tax dynamically in tax saving agent: {ex}")

    if not profile or not calculations:
        msg = "I need your financial profile details and tax calculation results to provide tax-saving recommendations. Please tell me about your salary and current investments!"
        return {
            "messages": [AIMessage(content=msg, name="TaxSavingAdvisor")],
            "next_agent": "supervisor"
        }
        
    llm = get_llm(temperature=0.2)
    structured_llm = llm.with_structured_output(RecommendationsList)
    
    # Prompt the LLM to structure recommendations
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are an expert Indian Tax Planning Advisor.\n"
            "Based on the taxpayer's profile, current tax calculations, and legal knowledge base references, "
            "generate specific tax-saving recommendations.\n"
            "Analyze whether the Old or New Regime is better, and suggest how the user can save tax:\n"
            "- For Old Regime: Recommend maximizing Section 80C (up to 1.5L), Section 80D (25k/50k), NPS Section 80CCD(1B) (50k), and HRA or Section 24b.\n"
            "- For New Regime: Emphasize that standard deductions are automated, but suggest Section 80CCD(2) (Employer NPS contribution up to 14% of Basic salary) which is allowed in the New Regime.\n"
            "Compute actual tax savings mathematically using the taxpayer's marginal tax rate where possible.\n\n"
            "Knowledge Base references:\n{context}\n\n"
            "Taxpayer Profile: {profile}\n"
            "Current Tax Calculations: {calculations}"
        )),
        ("user", "Analyze my profile and provide tax-saving recommendations with specific numbers.")
    ])
    
    chain = prompt | structured_llm
    
    # Build LangSmith trace config for tax saving recommendations
    trace_config = build_trace_config(
        run_name="tax_saving_recommendations",
        agent_name="tax_saving",
        user_id=user_id,
        session_id=session_id,
        tags=["recommendations", "tax-saving"],
        extra_metadata={
            "gross_salary": profile.get("gross_salary", 0),
            "recommended_regime": calculations.get("recommended_regime", "unknown"),
        },
    )
    
    try:
        recommendations = chain.invoke({
            "profile": json.dumps(profile),
            "calculations": json.dumps(calculations),
            "context": context
        }, config=trace_config)
        recs_list = [action.dict() for action in recommendations.actions]
        summary = recommendations.general_summary
    except Exception as e:
        logger.error(f"Failed to generate recommendations: {e}")
        recs_list = []
        summary = "I was unable to calculate custom tax savings recommendations. Please try again with complete profile fields."

    # Build response message
    response_msg = "### 💡 Personalized Tax Saving Recommendations\n\n"
    response_msg += f"{summary}\n\n"
    
    if recs_list:
        response_msg += "| Section | Strategy & Investment Action | Current | Suggested | Est. Savings |\n"
        response_msg += "| :--- | :--- | :--- | :--- | :--- |\n"
        for rec in recs_list:
            response_msg += (
                f"| **{rec['section']}** | {rec['description']} | "
                f"₹{rec['current_amount']:,.2f} | **₹{rec['recommended_amount']:,.2f}** | "
                f"₹{rec['potential_savings']:,.2f} |\n"
            )
        response_msg += "\n*Note: Section 80C, 80D, 80CCD(1B), and 24(b) interest deductions apply ONLY to the Old Tax Regime. Under the New Tax Regime, Employer NPS contribution (80CCD(2)) is the primary custom deduction allowed.*"
    else:
        response_msg += "No additional custom deductions found. Ensure your gross salary is updated to receive specific insights."
        
    return {
        "recommendations": recs_list,
        "messages": [AIMessage(content=response_msg, name="TaxSavingAdvisor")],
        "next_agent": "supervisor"
    }
