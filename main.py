
"""
Company Intelligence Aggregator - Main Entry Point

A production-ready LangGraph application that extracts and consolidates
company metadata from multiple LLM providers with validation and retry logic.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agent.app import main as app_main


def main() -> None:
    """CLI entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description="Company Intelligence Aggregator - Extract company metadata",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Default: OpenAI
  python main.py "Microsoft"        # Custom company
  python main.py "Google" -q        # Quiet mode (JSON only)
        """
    )
    parser.add_argument(
        "company_name",
        nargs="?",
        default="OpenAI",
        help="Company name to research (default: %(default)s)",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress headers (output JSON only)"
    )
    args = parser.parse_args()

    if not args.quiet:
        print(f"[*] Researching: {args.company_name}")
        print("=" * 70)

    result = app_main(args.company_name)

    if not args.quiet:
        print("\n[+] Results:")
        print("=" * 70)
    
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()



if __name__ == "__main__":
    main()
