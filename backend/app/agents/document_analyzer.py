import logging
from typing import Dict, Any
from langchain_core.messages import AIMessage
from app.agents.state import TaxAdvisorState
from app.database import SessionLocal
from app.models import TaxProfile

logger = logging.getLogger(__name__)

def document_analyzer_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Integrates parsed document data into the user profile,
    persists it, and outputs a chat notification detailing what was found.
    """
    logger.info("Running Document Analyzer Agent...")
    
    parsed_data = state.get("parsed_document_data", {})
    if not parsed_data:
        msg = "I did not receive any document data to analyze. Please upload a PDF Form 16 or Salary Slip to get started!"
        return {
            "messages": [AIMessage(content=msg, name="DocumentAnalyzer")],
            "next_agent": "supervisor"
        }
        
    # Merge parsed data into current user profile
    user_id = state.get("user_id")
    profile = state.get("user_profile", {}).copy()
    
    # Update profile dictionary
    for k, v in parsed_data.items():
        if v is not None and v > 0.0:
            profile[k] = v
            
    # Persist the merged data to the database
    if user_id:
        db = SessionLocal()
        try:
            db_profile = db.query(TaxProfile).filter(TaxProfile.user_id == user_id).first()
            if not db_profile:
                db_profile = TaxProfile(user_id=user_id)
                db.add(db_profile)
                db.commit()
                db.refresh(db_profile)
                
            for k, v in parsed_data.items():
                if v is not None and v > 0.0:
                    setattr(db_profile, k, v)
            db.commit()
            logger.info(f"Persisted parsed PDF data to user {user_id}'s profile.")
        except Exception as e:
            logger.error(f"Failed to persist parsed document data: {e}")
        finally:
            db.close()
            
    # Formulate extraction message
    msg = "📂 **Tax Document Analysis Complete!**\n\nI parsed your uploaded document and extracted the following details:\n"
    field_labels = {
        "gross_salary": "Gross Salary",
        "hra_received": "HRA Received",
        "rent_paid": "Rent Paid",
        "sec_80c": "Section 80C",
        "sec_80d": "Section 80D",
        "sec_80ccd_1b": "NPS Voluntary (80CCD(1B))",
        "sec_80ccd_2": "Employer NPS (80CCD(2))",
        "sec_24b": "Home Loan Interest (Sec 24b)"
    }
    
    for k, v in parsed_data.items():
        label = field_labels.get(k, k.replace('_', ' ').title())
        msg += f"- **{label}**: ₹{v:,.2f}\n"
        
    msg += "\nI have updated your profile automatically. You can now type *'calculate my tax'* to see the comparison, or *'how can I save tax'* for strategies!"
    
    return {
        "user_profile": profile,
        # Reset parsed document data so we don't process it repeatedly
        "parsed_document_data": {},
        "messages": [AIMessage(content=msg, name="DocumentAnalyzer")],
        "next_agent": "supervisor"
    }
