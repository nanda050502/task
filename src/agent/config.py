"""Configuration management for the Company Intelligence Aggregator.

Loads settings from environment variables with sensible defaults.
Enables LangSmith tracing for production observability.
Validates that prompt files exist and contain required placeholders.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def enable_langsmith_tracing():
    """Enable LangSmith tracing for observability in Studio.
    
    Set these environment variables for automatic trace collection:
    - LANGCHAIN_TRACING_V2=true
    - LANGCHAIN_PROJECT=<project-name>
    - LANGCHAIN_API_KEY=<your-langsmith-api-key>
    """
    os.environ.setdefault("LANGCHAIN_TRACING_V2", os.getenv("LANGCHAIN_TRACING_V2", "true"))
    os.environ.setdefault("LANGCHAIN_PROJECT", os.getenv("LANGCHAIN_PROJECT", "company-intelligence-aggregator"))
    # LANGCHAIN_API_KEY must be set in .env or environment


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    gemini_api_key: str
    gemini_model: str
    openrouter_api_key: str
    openrouter_model: str
    openrouter_app_name: str
    openrouter_http_referer: str
    judge_model: str
    judge_api_key: str
    prompts_dir: Path = PROMPTS_DIR


def load_settings() -> Settings:
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        openrouter_model=os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
        openrouter_app_name=os.getenv("OPENROUTER_APP_NAME", ""),
        openrouter_http_referer=os.getenv("OPENROUTER_HTTP_REFERER", ""),
        judge_model=os.getenv("JUDGE_MODEL", ""),
        judge_api_key=os.getenv("JUDGE_API_KEY", ""),
    )


def load_prompt_parts(prompts_dir: Path) -> Tuple[str, str]:
    system_path = prompts_dir / "system.txt"
    user_path = prompts_dir / "user.txt"
    if not system_path.exists() or not user_path.exists():
        raise FileNotFoundError("Missing prompts/system.txt or prompts/user.txt")

    system_text = system_path.read_text(encoding="utf-8").strip()
    user_text = user_path.read_text(encoding="utf-8").strip()

    if not system_text or not user_text:
        raise ValueError("Prompt files cannot be empty")
    if "{company_name}" not in user_text:
        raise ValueError("User prompt must include {company_name}")

    return system_text, user_text
