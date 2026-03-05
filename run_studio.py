#!/usr/bin/env python
"""Run LangGraph Studio server."""

import subprocess
import sys

# Run langgraph_api.cli server
result = subprocess.run(
    [sys.executable, "-m", "langgraph_api.cli", "--open-browser"],
    cwd=".",
)
sys.exit(result.returncode)
