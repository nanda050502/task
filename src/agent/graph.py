"""LangGraph workflow definition for the Company Intelligence Aggregator.

This module defines the multi-provider orchestration pipeline:

    Entry
      ↓
    Generation (parallel: Gemini, Groq, OpenRouter)
      ↓
    Validation (checks all 163 fields per provider)
      ↓
    Router (conditional: retry if failed fields and attempts < max)
      ↓
    Consolidation (score and select best values across providers)
      ↓
    Excel Export
      ↓
    End

The graph is lazy-loaded (built only when invoked) for faster imports and
LangGraph Studio compatibility.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph

from agent.state import GraphState, InputState, OutputState
from agent.config import load_settings, load_prompt_parts, enable_langsmith_tracing
from agent.validation_engine import MetadataRuleEngine
from agent.excel_writer import write_to_excel
from agent.nodes import (
    create_generation_node,
    create_validation_node,
    create_consolidation_node,
    should_retry,
)


def parse_json(text: str) -> Dict[str, Any]:
    """Extract and parse JSON from LLM output."""
    import re
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            return {}
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return {}


def normalize_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """Pass through parsed JSON, preserving structure."""
    return record if record else {}


def build_prompt(system_text: str, user_text: str, max_attempts: int):
    """Build ChatPromptTemplate with system, user, and retry prompts."""
    retry_user_text = (
        f"{user_text}\n\n"
        "Target parameters for this pass:\n"
        "{target_parameters}\n\n"
        "Validation feedback from previous pass (if any):\n"
        "{retry_feedback}\n\n"
        "Rules:\n"
        "- Return ONLY a valid JSON object.\n"
        "- Use exact parameter names as provided.\n"
        "- Include only requested target parameters for retry passes.\n"
        "- No markdown fences and no explanatory text."
    )
    return ChatPromptTemplate.from_messages(
        [
            ("system", system_text),
            ("user", retry_user_text),
        ]
    )


def build_graph() -> Any:
    """Build the complete StateGraph with all nodes and edges.
    
    Called lazily by get_graph() to enable faster imports and
    LangGraph Studio discovery.
    """
    # Enable LangSmith observability
    enable_langsmith_tracing()
    
    # Load settings and validate resources
    settings = load_settings()
    system_text, user_text = load_prompt_parts(settings.prompts_dir)
    
    project_root = Path(__file__).resolve().parents[2]  # src/agent/graph.py -> src -> root
    metadata_path = project_root / "meta_data_complete.json"
    schema_path = project_root / "schema_validation.json"
    
    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")
    
    # Initialize validator and configure max attempts
    validator = MetadataRuleEngine.from_metadata_file(metadata_path)
    max_attempts = max(1, int(os.getenv("VALIDATION_MAX_ATTEMPTS", "5")))
    
    # Build LLM provider configs
    provider_configs = {}
    startup_errors = {}
    
    if settings.groq_api_key:
        provider_configs["groq"] = {
            "type": "groq",
            "api_key": settings.groq_api_key,
            "model": settings.groq_model,
        }
    else:
        startup_errors["groq"] = "Missing GROQ_API_KEY"
    
    if settings.gemini_api_key:
        provider_configs["gemini"] = {
            "type": "gemini",
            "api_key": settings.gemini_api_key,
            "model": settings.gemini_model,
        }
    else:
        startup_errors["gemini"] = "Missing GEMINI_API_KEY"
    
    if settings.openrouter_api_key:
        provider_configs["openrouter"] = {
            "type": "openrouter",
            "api_key": settings.openrouter_api_key,
            "model": settings.openrouter_model,
            "http_referer": settings.openrouter_http_referer,
            "app_name": settings.openrouter_app_name,
        }
    else:
        startup_errors["openrouter"] = "Missing OPENROUTER_API_KEY"
    
    # Build prompt and parser
    prompt = build_prompt(system_text, user_text, max_attempts)
    parser = StrOutputParser()
    
    # Create StateGraph
    workflow = StateGraph(
        state_schema=GraphState,
        input_schema=InputState,
        output_schema=OutputState,
    )
    
    # Entry node: initialize state
    def entry_node(input_state: InputState | Dict[str, Any]) -> GraphState:
        """Initialize graph state from input."""
        if isinstance(input_state, dict):
            company_name = input_state.get("company_name", "")
        else:
            company_name = input_state.company_name
        
        return {
            "company_name": company_name,
            "records": {},
            "result": {},
        }
    
    workflow.add_node("entry", entry_node)
    workflow.add_edge(START, "entry")
    
    # Build and add provider nodes
    from agent.models import build_gemini_chain, build_groq_chain, build_openrouter_chain
    
    for provider_name, config in provider_configs.items():
        # Build chain factory function
        if config["type"] == "groq":
            def make_chain_fn():
                chain = build_groq_chain(
                    api_key=config["api_key"],
                    model=config["model"],
                    make_chain_fn=lambda llm: prompt | llm | parser | RunnableLambda(parse_json) | RunnableLambda(normalize_record),
                )
                return chain
        elif config["type"] == "gemini":
            def make_chain_fn():
                chain = build_gemini_chain(
                    api_key=config["api_key"],
                    primary_model=config["model"],
                    make_chain_fn=lambda llm: prompt | llm | parser | RunnableLambda(parse_json) | RunnableLambda(normalize_record),
                )
                return chain
        elif config["type"] == "openrouter":
            def make_chain_fn():
                chain = build_openrouter_chain(
                    api_key=config["api_key"],
                    primary_model=config["model"],
                    http_referer=config.get("http_referer"),
                    app_name=config.get("app_name"),
                    make_chain_fn=lambda llm: prompt | llm | parser | RunnableLambda(parse_json) | RunnableLambda(normalize_record),
                )
                return chain
        else:
            continue
        
        # Add generation and validation nodes
        gen_node_name = f"{provider_name}_generate"
        val_node_name = f"{provider_name}_validate"
        
        workflow.add_node(
            gen_node_name,
            create_generation_node(provider_name, make_chain_fn, validator, max_attempts)
        )
        workflow.add_node(
            val_node_name,
            create_validation_node(validator, max_attempts)
        )
        
        # Wire entry → generation → validation
        workflow.add_edge("entry", gen_node_name)
        workflow.add_edge(gen_node_name, val_node_name)
        
        # Conditional: validation → retry or consolidate
        workflow.add_conditional_edges(
            val_node_name,
            should_retry,
            {
                "generate_gemini": gen_node_name,  # Retry routes back to generation
                "consolidate": "consolidate",
            },
        )
    
    # Consolidation node
    consolidation_node = create_consolidation_node(
        expected_fields=validator.field_names,
        schema_path=schema_path,
        metadata_path=metadata_path,
    )
    workflow.add_node("consolidate", consolidation_node)
    
    # Excel export node
    def excel_node(state: GraphState) -> Dict[str, Any]:
        """Write enriched records to Excel workbook."""
        try:
            write_to_excel(
                state.get("result", {}),
                company_name=state.get("company_name", "Unknown")
            )
            print("[excel] Workbook written successfully")
        except Exception as e:
            print(f"[excel] Warning: Failed to write workbook: {e}")
        return {}
    
    workflow.add_node("excel", excel_node)
    workflow.add_edge("consolidate", "excel")
    workflow.add_edge("excel", END)
    
    return workflow.compile()


# Lazy-loaded cache for graph
_graph_cache: Any = None


def get_graph() -> Any:
    """Get or build the graph (lazy-loaded for faster imports).
    
    Returns:
        Compiled StateGraph ready for invocation
    """
    global _graph_cache
    if _graph_cache is None:
        _graph_cache = build_graph()
    return _graph_cache


# Lazy-loaded graph instance for LangSmith Studio discovery
graph = get_graph()

