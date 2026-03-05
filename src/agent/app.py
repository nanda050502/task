"""Entry point for running the Company Intelligence Aggregator.

Quick-start example:
    python -m agent.app
    
    Or programmatically:
    from agent.app import main
    
    result = main("OpenAI")
    print(result["consolidated_field_count"])
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

from agent.graph import get_graph, build_graph
from agent.nodes.consolidation import fallback_value_score
from agent.consolidation_rules import (
    load_rules_from_metadata_file,
    load_rules_from_schema_file,
)


def consolidate(
    records: Dict[str, Dict[str, Any]],
    startup_errors: Dict[str, str] | None = None,
    expected_fields: list[str] | None = None,
    schema_path: str | Path | None = None,
    metadata_path: str | Path | None = None,
) -> Dict[str, Any]:
    """Consolidate records by selecting best value per field (test compatibility function).
    
    This function maintains backward compatibility with tests that import consolidate from app.py.
    The actual consolidation logic is in nodes/consolidation.py.
    """
    consolidated: Dict[str, Any] = {}
    selected_by_field: Dict[str, Dict[str, Any]] = {}
    errors: Dict[str, str] = {}
    
    if startup_errors:
        errors.update(startup_errors)
    
    # Load consolidation rules
    schema_file = Path(schema_path).expanduser() if schema_path else None
    metadata_file = Path(metadata_path).expanduser() if metadata_path else None
    
    rule_set = None
    try:
        if schema_file and schema_file.exists():
            rule_set = load_rules_from_schema_file(str(schema_file))
        elif metadata_file and metadata_file.exists():
            rule_set = load_rules_from_metadata_file(str(metadata_file))
    except Exception as e:
        print(f"Warning: Could not load schema rules: {e}. Using fallback scoring.")
        rule_set = None
    
    # Discover all fields
    all_fields = set(expected_fields or [])
    for provider_name, record in records.items():
        if record.get("_error"):
            errors.setdefault(provider_name, str(record.get("_error")))
        for field in record.keys():
            if not field.startswith("_"):
                all_fields.add(field)
    
    # Score and consolidate
    for field in sorted(all_fields):
        best_provider = None
        best_value = None
        best_score = -1
        score_details = {}
        
        for provider_name, record in records.items():
            if field not in record or record.get("_error"):
                continue
            
            value = record.get(field)
            
            # Score using rules or fallback
            if rule_set:
                score = rule_set.score_field(field, value)
            else:
                score = fallback_value_score(value)
            
            score_details[provider_name] = {
                "value": value,
                "score": score,
            }
            
            if score > best_score:
                best_score = score
                best_provider = provider_name
                best_value = value
        
        consolidated[field] = best_value
        selected_by_field[field] = {
            "model": best_provider,
            "value": best_value,
            "score": best_score,
            "scores_by_model": score_details,
        }
    
    return {
        "consolidated": consolidated,
        "records": records,
        "selected_by_field": selected_by_field,
        "errors": errors,
    }


def main(company_name: str) -> Dict[str, Any]:
    """Run the aggregator for a company.
    
    Args:
        company_name: Name of company to research
        
    Returns:
        Dictionary with consolidated fields and attribution metadata
    """
    graph = get_graph()
    result = graph.invoke({"company_name": company_name})
    return result.get("result", {})


if __name__ == "__main__":
    # Quick test
    company = sys.argv[1] if len(sys.argv) > 1 else "OpenAI"
    result = main(company)
    print(json.dumps(result, indent=2, default=str))
