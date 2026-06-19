import logging
from typing import Dict, Any, Optional
from app.utils.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from app.agents.state import TaxAdvisorState
from app.database import SessionLocal
from app.models import TaxProfile
from app.utils.observability import build_trace_config

logger = logging.getLogger(__name__)

# Structured model for extracting tax profile fields
class ExtractedTaxProfile(BaseModel):
    assessment_year: Optional[str] = Field(None, description="Assessment Year, e.g., 'AY 2026-27'")
    age_group: Optional[str] = Field(None, description="Age group: 'under_60', 'senior' (60-80), or 'super_senior' (80+)")
    gross_salary: Optional[float] = Field(None, description="Annual gross salary from employment (INR)")
    hra_received: Optional[float] = Field(None, description="Annual House Rent Allowance (HRA) received from employer (INR)")
    rent_paid: Optional[float] = Field(None, description="Annual rent paid for accommodation (INR). Convert monthly rent to annual rent if necessary (multiply by 12).")
    metro_city: Optional[bool] = Field(None, description="Whether the taxpayer resides in a metro city (Delhi, Mumbai, Kolkata, Chennai)")
    other_income: Optional[float] = Field(None, description="Annual income from other sources (interest, capital gains, freelance, etc.) (INR)")
    sec_80c: Optional[float] = Field(None, description="Deductions under Section 80C (PPF, EPF, ELSS, LIC, housing principal, etc.) (INR)")
    sec_80d: Optional[float] = Field(None, description="Deductions under Section 80D (health insurance premium) (INR)")
    sec_80ccd_1b: Optional[float] = Field(None, description="Deductions under Section 80CCD(1B) (additional employee voluntary NPS contribution up to 50,000) (INR)")
    sec_80ccd_2: Optional[float] = Field(None, description="Deductions under Section 80CCD(2) (employer's contribution to NPS) (INR)")
    sec_24b: Optional[float] = Field(None, description="Section 24(b) Home loan interest paid for self-occupied house (INR)")
    other_deductions: Optional[float] = Field(None, description="Other tax deductions (INR)")

def user_profile_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Parses dialogue history to extract tax profile changes, merges them with the database profile,
    and updates the state.
    """
    logger.info("Running User Profile Agent...")
    
    user_id = state.get("user_id")
    session_id = state.get("session_id", "")
    
    # 1. Initialize LLM with structured output
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(ExtractedTaxProfile)
    
    # 2. Setup prompt to extract fields from the latest user message in history
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a tax data extractor specializing in Indian Taxation.\n"
            "Your task is to review the conversation and extract the taxpayer's financial variables.\n"
            "CRITICAL: If the user provides a monthly figure (e.g., 'rent of 20,000 per month' or 'HRA is 30k monthly'), "
            "you MUST multiply it by 12 to convert it to an ANNUAL figure for the tax profile.\n"
            "Only extract values that are explicitly mentioned or clearly implied in the conversation history.\n"
            "For boolean values like metro_city, set to true if they mention living in Mumbai, Delhi, Kolkata, or Chennai."
        )),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | structured_llm
    
    # Build LangSmith trace config for profile extraction
    trace_config = build_trace_config(
        run_name="user_profile_extraction",
        agent_name="user_profile",
        user_id=user_id,
        session_id=session_id,
        tags=["profile", "extraction"],
    )
    
    # 3. Invoke extraction
    try:
        extracted = chain.invoke({"messages": state["messages"]}, config=trace_config)
    except Exception as e:
        logger.error(f"Failed to extract profile with LLM: {e}")
        extracted = ExtractedTaxProfile()

    # 4. Merge with existing database profile
    merged_profile_dict = state.get("user_profile", {}).copy()
    
    if user_id:
        db = SessionLocal()
        try:
            db_profile = db.query(TaxProfile).filter(TaxProfile.user_id == user_id).first()
            if not db_profile:
                # Create a new profile if it doesn't exist
                db_profile = TaxProfile(user_id=user_id)
                db.add(db_profile)
                db.commit()
                db.refresh(db_profile)
                
            # Update database profile with extracted fields
            extracted_dict = extracted.dict(exclude_unset=True)
            for key, val in extracted_dict.items():
                if val is not None:
                    setattr(db_profile, key, val)
                    
            db.commit()
            db.refresh(db_profile)
            
            # Serialize database profile to return in state
            for col in db_profile.__table__.columns:
                if col.name not in ("id", "user_id", "updated_at"):
                    merged_profile_dict[col.name] = getattr(db_profile, col.name)
        except Exception as e:
            logger.error(f"Database error in User Profile Agent: {e}")
            # Fallback to in-memory merging if DB fails
            extracted_dict = extracted.dict(exclude_unset=True)
            for key, val in extracted_dict.items():
                if val is not None:
                    merged_profile_dict[key] = val
        finally:
            db.close()
    else:
        # Fallback to in-memory merging if no user_id (anonymous session)
        extracted_dict = extracted.dict(exclude_unset=True)
        for key, val in extracted_dict.items():
            if val is not None:
                merged_profile_dict[key] = val

    # 5. Return updated state components
    return {
        "user_profile": merged_profile_dict,
        "next_agent": "supervisor"
    }
