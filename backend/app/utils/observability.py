"""
Observability Utilities for LangSmith Integration.

Provides centralized tracing helpers, custom callback handlers,
token usage tracking, and feedback collection for the AI Tax Advisor system.
"""

import os
import time
import logging
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from app.config import settings

logger = logging.getLogger("app.observability")


# ==========================================
# TRACE CONFIG BUILDER
# ==========================================

def build_trace_config(
    run_name: str,
    agent_name: str = "",
    user_id: int = None,
    session_id: str = "",
    tags: List[str] = None,
    extra_metadata: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Builds a LangChain RunnableConfig with LangSmith trace metadata.
    
    This enables structured tracing in LangSmith with:
    - Custom run names for easy identification in the trace dashboard
    - Tags for filtering and grouping traces
    - Metadata for attaching user/session context to each trace
    
    Args:
        run_name: Human-readable name for this trace run (e.g., "supervisor_routing")
        agent_name: Name of the agent executing this run
        user_id: The authenticated user's database ID
        session_id: The active chat session ID
        tags: Additional tags for filtering in LangSmith
        extra_metadata: Any additional metadata to attach to the trace
    
    Returns:
        A RunnableConfig dict to pass to chain.invoke(..., config=config)
    """
    trace_tags = [
        "tax-advisor",
        f"agent:{agent_name}" if agent_name else "agent:unknown",
    ]
    if tags:
        trace_tags.extend(tags)
    
    trace_metadata = {
        "application": "ai-tax-advisor-india",
        "agent_name": agent_name,
    }
    if user_id is not None:
        trace_metadata["user_id"] = str(user_id)
        trace_tags.append(f"user:{user_id}")
    if session_id:
        trace_metadata["session_id"] = session_id
        trace_tags.append(f"session:{session_id}")
    if extra_metadata:
        trace_metadata.update(extra_metadata)
    
    return {
        "run_name": run_name,
        "tags": trace_tags,
        "metadata": trace_metadata,
        "callbacks": [TokenUsageTracker()],
    }


# ==========================================
# TOKEN USAGE TRACKING CALLBACK
# ==========================================

class TokenUsageTracker(BaseCallbackHandler):
    """
    Custom LangChain callback handler that tracks token usage and latency
    for each LLM call. Logs metrics for cost monitoring and performance analysis.
    
    Tracked metrics per call:
    - Prompt tokens
    - Completion tokens
    - Total tokens
    - Latency (seconds)
    - Model name
    """
    
    def __init__(self):
        super().__init__()
        self._start_times: Dict[str, float] = {}
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_tokens = 0
        self.call_count = 0
        
    def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Record the start time of an LLM call for latency measurement."""
        self._start_times[str(run_id)] = time.time()
        
    def on_chat_model_start(
        self,
        serialized: Dict[str, Any],
        messages: List,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Record the start time of a Chat Model call for latency measurement."""
        self._start_times[str(run_id)] = time.time()
        
    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """
        Called when an LLM call completes.
        Extracts token usage from the response and logs metrics.
        """
        latency = 0.0
        run_id_str = str(run_id)
        if run_id_str in self._start_times:
            latency = time.time() - self._start_times.pop(run_id_str)
        
        self.call_count += 1
        
        # Extract token usage from LLM response metadata
        token_usage = {}
        if response.llm_output and isinstance(response.llm_output, dict):
            token_usage = response.llm_output.get("token_usage", {})
        
        prompt_tokens = token_usage.get("prompt_tokens", 0)
        completion_tokens = token_usage.get("completion_tokens", 0)
        total = token_usage.get("total_tokens", prompt_tokens + completion_tokens)
        
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_tokens += total
        
        # Estimate cost (GPT-4o-mini pricing: $0.15/1M input, $0.60/1M output)
        estimated_cost = (prompt_tokens * 0.15 / 1_000_000) + (completion_tokens * 0.60 / 1_000_000)
        
        logger.info(
            f"[LLM Metrics] Call #{self.call_count} | "
            f"Tokens: {prompt_tokens}in + {completion_tokens}out = {total}total | "
            f"Latency: {latency:.2f}s | "
            f"Est. Cost: ${estimated_cost:.6f}"
        )
        
    def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        """Log LLM errors with latency context."""
        run_id_str = str(run_id)
        latency = 0.0
        if run_id_str in self._start_times:
            latency = time.time() - self._start_times.pop(run_id_str)
        logger.error(f"[LLM Error] After {latency:.2f}s: {error}")
    
    def get_summary(self) -> Dict[str, Any]:
        """Returns a summary of all tracked token usage and costs."""
        total_cost = (
            (self.total_prompt_tokens * 0.15 / 1_000_000) +
            (self.total_completion_tokens * 0.60 / 1_000_000)
        )
        return {
            "total_llm_calls": self.call_count,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_tokens,
            "estimated_total_cost_usd": round(total_cost, 6),
        }


# ==========================================
# LANGSMITH FEEDBACK CLIENT
# ==========================================

def submit_langsmith_feedback(
    run_id: str,
    score: float,
    feedback_key: str = "user_rating",
    comment: str = ""
) -> bool:
    """
    Submits user feedback to LangSmith for a specific trace run.
    
    This enables tracking user satisfaction and correlating it with
    specific agent responses for evaluation and improvement.
    
    Args:
        run_id: The LangSmith trace run ID to attach feedback to
        score: Numeric score (0.0 to 1.0) representing quality
        feedback_key: Category of feedback (e.g., 'user_rating', 'accuracy', 'helpfulness')
        comment: Optional text comment from the user
    
    Returns:
        True if feedback was submitted successfully, False otherwise
    """
    if not settings.LANGCHAIN_API_KEY or settings.LANGCHAIN_TRACING_V2.lower() != "true":
        logger.warning("LangSmith feedback skipped: Tracing is not enabled or API key missing.")
        return False
    
    try:
        from langsmith import Client
        
        client = Client(
            api_url=settings.LANGCHAIN_ENDPOINT,
            api_key=settings.LANGCHAIN_API_KEY,
        )
        
        client.create_feedback(
            run_id=run_id,
            key=feedback_key,
            score=score,
            comment=comment,
        )
        
        logger.info(f"[LangSmith Feedback] Submitted: run={run_id}, key={feedback_key}, score={score}")
        return True
    except ImportError:
        logger.warning("langsmith package not installed. Install with: pip install langsmith")
        return False
    except Exception as e:
        logger.error(f"[LangSmith Feedback] Failed to submit: {e}")
        return False


# ==========================================
# OBSERVABILITY HEALTH CHECK
# ==========================================

def check_observability_health() -> Dict[str, Any]:
    """
    Performs a health check on the observability infrastructure.
    
    Checks:
    - Whether LangSmith tracing is enabled via environment variables
    - Whether the LangSmith API key is configured
    - Whether the LangSmith endpoint is reachable
    
    Returns:
        A dictionary with the health status of each component
    """
    health = {
        "langsmith_tracing_enabled": os.environ.get("LANGCHAIN_TRACING_V2", "false").lower() == "true",
        "langsmith_api_key_set": bool(settings.LANGCHAIN_API_KEY),
        "langsmith_project": settings.LANGCHAIN_PROJECT,
        "langsmith_endpoint": settings.LANGCHAIN_ENDPOINT,
        "langsmith_reachable": False,
    }
    
    if health["langsmith_api_key_set"]:
        try:
            import requests
            resp = requests.get(
                f"{settings.LANGCHAIN_ENDPOINT}/ok",
                headers={"x-api-key": settings.LANGCHAIN_API_KEY},
                timeout=5
            )
            health["langsmith_reachable"] = resp.status_code == 200
        except Exception as e:
            logger.warning(f"LangSmith health check failed: {e}")
            health["langsmith_reachable"] = False
    
    return health


# ==========================================
# LOGS CORRELATION WITH TRACE ID
# ==========================================

class LangSmithTraceFilter(logging.Filter):
    """
    Python logging Filter that dynamically injects the current LangSmith
    trace_id into the log record, if executing within an active trace context.
    """
    def filter(self, record):
        try:
            from langsmith.run_helpers import get_current_run_tree
            run = get_current_run_tree()
            record.trace_id = str(run.trace_id) if run else "n/a"
        except Exception:
            record.trace_id = "n/a"
        return True


def setup_observability_logging():
    """
    Configures Python standard logging to dynamically output LangSmith trace IDs in log records.
    """
    # Create the filter
    trace_filter = LangSmithTraceFilter()
    
    # Get the root logger
    root_logger = logging.getLogger()
    
    # Configure formatter with trace_id
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] [trace_id=%(trace_id)s] %(name)s - %(message)s"
    )
    
    # Apply filter and formatter to all handlers
    for handler in root_logger.handlers:
        handler.addFilter(trace_filter)
        handler.setFormatter(formatter)
        
    # If no handlers exist, configure basic config with the formatter
    if not root_logger.handlers:
        handler = logging.StreamHandler()
        handler.addFilter(trace_filter)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)
    else:
        # Also ensure root logger level is INFO or as desired
        root_logger.setLevel(logging.INFO)
        
    logger.info("Observability trace ID logs correlation configured successfully.")
