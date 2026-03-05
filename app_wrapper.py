"""LangGraph agent - wrapper for studio."""
import sys
from pathlib import Path

# Add src to path so agent module can be found
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import and export the graph
from agent.graph import graph

__all__ = ["graph"]
