import logging
from typing import List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, BaseMessage

from app.agents.state import TaxAdvisorState
from app.agents.supervisor import supervisor_agent
from app.agents.user_profile import user_profile_agent
from app.agents.tax_calculator import tax_calculation_agent
from app.agents.tax_saving import tax_saving_agent
from app.agents.rag_retriever import rag_retriever_agent
from app.agents.document_analyzer import document_analyzer_agent
from app.agents.report_generator import report_generator_agent

from app.database import SessionLocal
from app.models import TaxProfile

logger = logging.getLogger(__name__)

# 1. Setup the Graph Workflow
workflow = StateGraph(TaxAdvisorState)

# 2. Add Nodes
workflow.add_node("supervisor", supervisor_agent)
workflow.add_node("user_profile", user_profile_agent)
workflow.add_node("tax_calculator", tax_calculation_agent)
workflow.add_node("tax_saving", tax_saving_agent)
workflow.add_node("rag_retriever", rag_retriever_agent)
workflow.add_node("document_analyzer", document_analyzer_agent)
workflow.add_node("report_generator", report_generator_agent)

# 3. Set entry point
workflow.set_entry_point("supervisor")

# 4. Set routing conditional edges
def route_next(state: TaxAdvisorState) -> str:
    return state["next_agent"]

workflow.add_conditional_edges(
    "supervisor",
    route_next,
    {
        "user_profile": "user_profile",
        "tax_calculator": "tax_calculator",
        "tax_saving": "tax_saving",
        "rag_retriever": "rag_retriever",
        "document_analyzer": "document_analyzer",
        "report_generator": "report_generator",
        "respond": END
    }
)

# 5. Connect all nodes back to supervisor to allow iterative steps
workflow.add_edge("user_profile", "supervisor")
workflow.add_edge("tax_calculator", "supervisor")
workflow.add_edge("tax_saving", "supervisor")
workflow.add_edge("rag_retriever", "supervisor")
workflow.add_edge("document_analyzer", "supervisor")
workflow.add_edge("report_generator", "supervisor")

# 6. Compile the graph
agent_graph = workflow.compile()

def load_user_profile(user_id: int) -> dict:
    """Helper to fetch a user profile from the database as a dictionary."""
    db = SessionLocal()
    profile_dict = {}
    try:
        db_profile = db.query(TaxProfile).filter(TaxProfile.user_id == user_id).first()
        if db_profile:
            for col in db_profile.__table__.columns:
                if col.name not in ("id", "user_id", "updated_at"):
                    profile_dict[col.name] = getattr(db_profile, col.name)
    except Exception as e:
        logger.error(f"Failed to load profile in runner: {e}")
    finally:
        db.close()
    return profile_dict

def run_agent_workflow(
    messages: List[BaseMessage],
    user_id: int,
    session_id: str,
    parsed_doc_data: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Executes the multi-agent graph with database-loaded user profiles,
    and returns updated profiles, calculations, recommendations, and messages.
    """
    # Load profile from database
    profile = load_user_profile(user_id)
    
    # Calculate tax if profile has a valid gross salary
    initial_calcs = {}
    if profile and profile.get("gross_salary", 0.0) > 0.0:
        try:
            from app.utils.tax_calculator import calculate_tax
            initial_calcs = calculate_tax(profile)
        except Exception as ex:
            logger.error(f"Failed to pre-compute initial tax calculations: {ex}")
            
    # Initialize state
    initial_state = TaxAdvisorState(
        messages=messages,
        next_agent="supervisor",
        user_id=user_id,
        session_id=session_id,
        user_profile=profile,
        tax_calculations=initial_calcs,
        recommendations=[],
        retrieved_context="",
        parsed_document_data=parsed_doc_data or {},
        report_url="",
        error=""
    )
    
    logger.info(f"Triggering graph execution for user {user_id}, session {session_id}")
    try:
        final_state = agent_graph.invoke(initial_state, config={"recursion_limit": 25})
        return final_state
    except Exception as e:
        logger.error(f"Graph execution failed: {e}")
        return {
            "messages": [HumanMessage(content="An unexpected error occurred during tax reasoning.")],
            "user_profile": profile,
            "tax_calculations": {},
            "recommendations": [],
            "report_url": "",
            "error": str(e)
        }
