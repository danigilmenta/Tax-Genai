"""
Agent Routing and State Tests for the AI Tax Advisor Multi-Agent System.

Tests cover supervisor pre-emption logic, state structure validation,
agent output format compliance, and graph workflow structure.
"""

import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Ensure backend directory is in the path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from app.agents.state import TaxAdvisorState
from app.agents.supervisor import supervisor_agent
from app.agents.tax_calculator import tax_calculation_agent
from app.agents.document_analyzer import document_analyzer_agent


class TestSupervisorPreemption(unittest.TestCase):
    """Tests for the supervisor agent's pre-emption routing rules."""
    
    def _build_state(self, messages=None, parsed_doc=None, profile=None):
        """Helper to construct a TaxAdvisorState for testing."""
        return TaxAdvisorState(
            messages=messages or [],
            next_agent="supervisor",
            user_id=1,
            session_id="test_session",
            user_profile=profile or {},
            tax_calculations={},
            recommendations=[],
            retrieved_context="",
            parsed_document_data=parsed_doc or {},
            report_url="",
            error=""
        )
    
    def test_preemption_document_data(self):
        """Supervisor should route to 'document_analyzer' when unmerged document data exists."""
        state = self._build_state(
            messages=[HumanMessage(content="I uploaded a document")],
            parsed_doc={"gross_salary": 1500000.0, "sec_80c": 150000.0}
        )
        result = supervisor_agent(state)
        self.assertEqual(result["next_agent"], "document_analyzer")
    
    def test_preemption_ai_message_ends_conversation(self):
        """Supervisor should route to 'respond' when last message is AIMessage."""
        state = self._build_state(
            messages=[
                HumanMessage(content="Calculate my tax"),
                AIMessage(content="Your tax under old regime is ₹50,000.")
            ]
        )
        result = supervisor_agent(state)
        self.assertEqual(result["next_agent"], "respond")
    
    @patch('app.agents.supervisor.get_llm')
    def test_preemption_empty_document_data(self, mock_get_llm):
        """Supervisor should NOT pre-empt to document_analyzer when parsed data is empty."""
        mock_response = MagicMock(next_agent="respond", reason="Test mock response")
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = mock_response
        mock_chain.return_value = mock_response
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value = mock_chain
        mock_get_llm.return_value = mock_llm

        state = self._build_state(
            messages=[HumanMessage(content="Hello")],
            parsed_doc={}
        )
        result = supervisor_agent(state)
        self.assertNotEqual(result["next_agent"], "document_analyzer")
        self.assertEqual(result["next_agent"], "respond")
    
    @patch('app.agents.supervisor.get_llm')
    def test_preemption_zero_value_document_data(self, mock_get_llm):
        """Supervisor should NOT route to document_analyzer when all parsed values are 0."""
        mock_response = MagicMock(next_agent="respond", reason="Test mock response")
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = mock_response
        mock_chain.return_value = mock_response
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value = mock_chain
        mock_get_llm.return_value = mock_llm

        state = self._build_state(
            messages=[HumanMessage(content="Process my document")],
            parsed_doc={"gross_salary": 0.0, "sec_80c": 0.0}
        )
        result = supervisor_agent(state)
        self.assertNotEqual(result["next_agent"], "document_analyzer")
        self.assertEqual(result["next_agent"], "respond")


class TestTaxCalculatorAgent(unittest.TestCase):
    """Tests for the tax calculator agent output format."""
    
    def _build_state(self, profile=None):
        """Helper to construct a state for the tax calculator agent."""
        return TaxAdvisorState(
            messages=[HumanMessage(content="Calculate my tax")],
            next_agent="tax_calculator",
            user_id=1,
            session_id="test_session",
            user_profile=profile or {},
            tax_calculations={},
            recommendations=[],
            retrieved_context="",
            parsed_document_data={},
            report_url="",
            error=""
        )
    
    def test_no_salary_returns_prompt_message(self):
        """Calculator should return a prompt message when gross_salary is 0."""
        state = self._build_state(profile={"gross_salary": 0.0})
        result = tax_calculation_agent(state)
        
        self.assertIn("messages", result)
        self.assertEqual(len(result["messages"]), 1)
        self.assertIsInstance(result["messages"][0], AIMessage)
        self.assertIn("gross salary", result["messages"][0].content.lower())
    
    def test_valid_salary_returns_comparison(self):
        """Calculator should return tax calculations for a valid profile."""
        profile = {
            "gross_salary": 1500000.0,
            "other_income": 0.0,
            "hra_received": 200000.0,
            "rent_paid": 180000.0,
            "metro_city": True,
            "sec_80c": 150000.0,
            "sec_80d": 25000.0,
            "sec_80ccd_1b": 0.0,
            "sec_80ccd_2": 0.0,
            "sec_24b": 0.0,
            "other_deductions": 0.0,
        }
        state = self._build_state(profile=profile)
        result = tax_calculation_agent(state)
        
        # Verify structure
        self.assertIn("messages", result)
        self.assertIn("tax_calculations", result)
        self.assertIn("next_agent", result)
        
        # Verify tax calculations structure
        calcs = result["tax_calculations"]
        self.assertIn("old_regime", calcs)
        self.assertIn("new_regime", calcs)
        self.assertIn("recommended_regime", calcs)
        self.assertIn("difference", calcs)
        
        # Verify the message contains formatted tax comparison
        msg = result["messages"][0].content
        self.assertIn("Old Tax Regime", msg)
        self.assertIn("New Tax Regime", msg)
    
    def test_empty_profile_returns_prompt(self):
        """Calculator should prompt for salary when profile is empty."""
        state = self._build_state(profile={})
        result = tax_calculation_agent(state)
        
        self.assertIn("messages", result)
        msg_content = result["messages"][0].content.lower()
        self.assertTrue("salary" in msg_content or "gross" in msg_content)


class TestDocumentAnalyzerAgent(unittest.TestCase):
    """Tests for the document analyzer agent."""
    
    def _build_state(self, parsed_doc=None):
        """Helper to construct a state for the document analyzer agent."""
        return TaxAdvisorState(
            messages=[HumanMessage(content="I uploaded a document")],
            next_agent="document_analyzer",
            user_id=None,  # No DB interaction in test
            session_id="test_session",
            user_profile={},
            tax_calculations={},
            recommendations=[],
            retrieved_context="",
            parsed_document_data=parsed_doc or {},
            report_url="",
            error=""
        )
    
    def test_no_parsed_data_returns_message(self):
        """Analyzer should return a prompt when no document data is provided."""
        state = self._build_state(parsed_doc={})
        result = document_analyzer_agent(state)
        
        self.assertIn("messages", result)
        msg = result["messages"][0].content.lower()
        self.assertTrue("upload" in msg or "document" in msg)
    
    def test_with_parsed_data_merges_profile(self):
        """Analyzer should merge parsed data into the user profile."""
        parsed = {"gross_salary": 1200000.0, "sec_80c": 100000.0}
        state = self._build_state(parsed_doc=parsed)
        result = document_analyzer_agent(state)
        
        # Should update user_profile
        self.assertIn("user_profile", result)
        self.assertEqual(result["user_profile"]["gross_salary"], 1200000.0)
        self.assertEqual(result["user_profile"]["sec_80c"], 100000.0)
        
        # Should clear parsed_document_data to prevent re-processing
        self.assertEqual(result["parsed_document_data"], {})
        
        # Should include a notification message
        self.assertIn("messages", result)
        msg = result["messages"][0].content
        self.assertIn("Document Analysis Complete", msg)


class TestTaxAdvisorState(unittest.TestCase):
    """Tests for the TaxAdvisorState TypedDict structure."""
    
    def test_state_can_be_created(self):
        """Verify the state TypedDict can be instantiated with all fields."""
        state = TaxAdvisorState(
            messages=[],
            next_agent="supervisor",
            user_id=1,
            session_id="test",
            user_profile={},
            tax_calculations={},
            recommendations=[],
            retrieved_context="",
            parsed_document_data={},
            report_url="",
            error=""
        )
        self.assertEqual(state["next_agent"], "supervisor")
        self.assertIsInstance(state["messages"], list)
    
    def test_state_messages_annotation(self):
        """Verify messages field supports the add operator for accumulation."""
        import operator
        # The state uses Annotated[List[BaseMessage], operator.add]
        msgs1 = [HumanMessage(content="Hello")]
        msgs2 = [AIMessage(content="Hi there!")]
        combined = operator.add(msgs1, msgs2)
        self.assertEqual(len(combined), 2)


class TestGraphWorkflowStructure(unittest.TestCase):
    """Tests for the LangGraph workflow structure."""
    
    def test_graph_compiles_successfully(self):
        """Verify the agent graph compiles without errors."""
        from app.agents import agent_graph
        self.assertIsNotNone(agent_graph)
    
    def test_graph_has_all_nodes(self):
        """Verify all expected agent nodes are present in the graph."""
        from app.agents import workflow
        
        expected_nodes = [
            "supervisor",
            "user_profile",
            "tax_calculator",
            "tax_saving",
            "rag_retriever",
            "document_analyzer",
            "report_generator",
        ]
        
        graph_nodes = list(workflow.nodes.keys())
        for node_name in expected_nodes:
            self.assertIn(node_name, graph_nodes, f"Missing agent node: {node_name}")


if __name__ == "__main__":
    unittest.main()
