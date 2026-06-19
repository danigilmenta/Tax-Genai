import logging
from typing import Dict, Any
from langchain_core.messages import AIMessage
from app.agents.state import TaxAdvisorState
from app.utils.report_generator_pdf import generate_pdf_report

logger = logging.getLogger(__name__)

def report_generator_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Invokes the PDF report generation utility using current state calculations and recommendations,
    and returns a chat message with a download link.
    """
    logger.info("Running Report Generator Agent...")
    
    calculations = state.get("tax_calculations", {})
    recommendations = state.get("recommendations", [])
    session_id = state.get("session_id", "default")
    
    if not calculations and state.get("user_profile") and state["user_profile"].get("gross_salary", 0.0) > 0.0:
        try:
            from app.utils.tax_calculator import calculate_tax
            calculations = calculate_tax(state["user_profile"])
        except Exception as ex:
            logger.error(f"Failed to calculate tax dynamically in report generator: {ex}")

    if not calculations:
        msg = "I can only generate a tax planning report after we have calculated your tax liability. Please provide your income details first!"
        return {
            "messages": [AIMessage(content=msg, name="ReportGenerator")],
            "next_agent": "supervisor"
        }
        
    # Generate the PDF file
    report_url = generate_pdf_report(session_id, calculations, recommendations)
    
    if report_url:
        msg = (
            "📄 **Your Tax Planning Report is Ready!**\n\n"
            f"I have compiled your profile, regime comparisons, and recommendations into a formatted PDF document. "
            f"You can download it using the link below:\n\n"
            f"📥 **[Download Tax Planning Report (PDF)]({report_url})**\n\n"
            "Let me know if you want to explore any of the recommendations in more detail!"
        )
    else:
        msg = "I'm sorry, I encountered an issue generating your PDF report. However, all comparison details are visible in the chat history above!"
        
    return {
        "report_url": report_url,
        "messages": [AIMessage(content=msg, name="ReportGenerator")],
        "next_agent": "supervisor"
    }
