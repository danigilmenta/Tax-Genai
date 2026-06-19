from typing import TypedDict, List, Dict, Any, Annotated
import operator
from langchain_core.messages import BaseMessage

class TaxAdvisorState(TypedDict):
    # Chat history
    messages: Annotated[List[BaseMessage], operator.add]
    
    # Routing controls
    next_agent: str
    
    # Internal variables
    user_id: int
    session_id: str
    
    # Structured profiles and outputs
    user_profile: Dict[str, Any]
    tax_calculations: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    retrieved_context: str
    parsed_document_data: Dict[str, Any]
    report_url: str
    error: str
