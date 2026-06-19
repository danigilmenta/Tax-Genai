import logging
from typing import Dict, Any
from app.utils.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage
from pydantic import BaseModel, Field
from app.agents.state import TaxAdvisorState
from app.utils.observability import build_trace_config

logger = logging.getLogger(__name__)

# Structured model for supervisor routing
class RouteResponse(BaseModel):
    next_agent: str = Field(
        description="The next agent to route to. Must be one of: "
                    "'user_profile' (if user shares personal/financial details or updates figures), "
                    "'tax_calculator' (if user asks to compute/calculate tax or compare regimes), "
                    "'tax_saving' (if user wants saving strategies, investments, or tips), "
                    "'rag_retriever' (if user asks general tax questions, limits, rules, or sections), "
                    "'document_analyzer' (if state has unmerged parsed_document_data), "
                    "'report_generator' (if user wants to download a PDF report), "
                    "or 'respond' (if the final agent output is complete and ready to show)."
    )
    reason: str = Field(description="Explanation of routing choice.")

def supervisor_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Decides which agent node to invoke next.
    If the state contains unprocessed document data, overrides normal routing to invoke document_analyzer.
    """
    logger.info("Running Supervisor Agent...")
    
    # Pre-emption 1: If there is parsed document data that hasn't been merged yet,
    # route immediately to document_analyzer to update the profile.
    parsed_doc = state.get("parsed_document_data", {})
    if parsed_doc and any(v > 0.0 for v in parsed_doc.values()):
        logger.info("Detected unmerged document data. Routing directly to Document Analyzer.")
        return {"next_agent": "document_analyzer"}
        
    # Pre-emption 2: If the last message is an AIMessage, it means an agent has just responded.
    # Route immediately to respond (END) to show it to the user.
    messages = state.get("messages", [])
    if messages and isinstance(messages[-1], AIMessage):
        logger.info("Last message is an AIMessage. Routing to respond (END).")
        return {"next_agent": "respond"}
        
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(RouteResponse)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are the Supervisor Agent of a Multi-Agent Tax Advisory system for Indian Taxpayers.\n"
            "Your role is to orchestrate the chat workflow by routing to the appropriate agent based on conversation flow.\n\n"
            "Routing Rules:\n"
            "1. If the user provides financial info (salary, HRA, rent, age, 80C/80D investments), route to 'user_profile' to extract and save it.\n"
            "2. If the user wants to calculate tax, check liability, compare Old vs New regimes, or has updated their profile and needs a new calculation, route to 'tax_calculator'.\n"
            "3. If the user asks how to save tax, wants investment advice, or wants to optimize deductions, route to 'tax_saving'.\n"
            "4. If the user asks general questions about tax laws, sections (e.g. 80D limits, HRA rules, 87A rebate), route to 'rag_retriever' to get references.\n"
            "5. If the user asks for a report, PDF download, or printable summary, route to 'report_generator'.\n"
            "6. If the assistant has just answered the query (e.g., the last message is from TaxCalculator, TaxSavingAdvisor, or ReportGenerator providing the solution), or the input is simple chat/greetings, route to 'respond'.\n\n"
            "Review the recent message log and decide the next node."
        )),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | structured_llm
    
    # Build LangSmith trace config with metadata
    trace_config = build_trace_config(
        run_name="supervisor_routing_decision",
        agent_name="supervisor",
        user_id=state.get("user_id"),
        session_id=state.get("session_id", ""),
        tags=["routing", "orchestration"],
    )
    
    try:
        decision = chain.invoke({"messages": state["messages"]}, config=trace_config)
        next_agent = decision.next_agent
        logger.info(f"Supervisor Decision: {next_agent} (Reason: {decision.reason})")
    except Exception as e:
        logger.error(f"Supervisor failed to route: {e}")
        next_agent = "respond"
        
    return {"next_agent": next_agent}
