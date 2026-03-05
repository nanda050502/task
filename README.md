# Company Intelligence Aggregator

Multi-provider LLM system that queries Groq, Gemini, and OpenRouter in parallel to generate comprehensive company metadata (163 fields), validates each provider output with a rule engine, retries failed parameters, and then consolidates results using parameter-specific scoring.

## 🚀 Features

- **Multi-Provider Architecture**: Parallel queries to Groq, Gemini, and OpenRouter with fault tolerance and fallback models
- **Validation + Retry Engine**: Each provider output is validated field-by-field; failed parameters are regenerated in retry passes
- **Rule-Based Consolidation**: Parameter-specific scoring system that selects best values based on validation rules, not just content length
- **Schema-Driven**: Generates 130+ validated metadata fields covering business, financials, culture, technology, and governance
- **Intelligent Attribution**: Tracks which provider "won" each field with transparency into scoring decisions
- **Excel Export**: Auto-formatted workbook export with consolidated results and provider attribution
- **LangSmith Studio**: Full LangGraph integration for visualization, tracing, and debugging
- **Fault-Tolerant**: Continues execution even if individual providers fail; designed to produce results with partial data

## 📁 Project Structure

This project uses a **single source of truth** architecture: all runtime code and scripts are in `langgraph-app/`.

```
langgraph/
├── langgraph-app/                    # Production source code and scripts (single source of truth)
│   ├── src/agent/
│   │   ├── __init__.py
│   │   ├── app.py                   # Main LangGraph orchestration with rule-based consolidation
│   │   ├── config.py                # Configuration loading from .env
│   │   ├── excel_writer.py          # Excel export with attribution
│   │   ├── consolidation_rules.py   # Rule-based scoring engine
│   │   ├── graph.py                 # LangGraph Studio entry point
│   │   ├── models/                  # LLM provider integrations
│   │   │   ├── gemini.py
│   │   │   ├── groq.py
│   │   │   └── openrouter.py
│   │   └── prompts/                 # Prompt templates
│   │       ├── system.txt
│   │       └── user.txt
│   ├── langgraph.json               # LangGraph configuration
│   ├── pyproject.toml               # Package configuration
│   ├── main.py                      # Local CLI entrypoint
│   ├── query_thread.py              # Thread query helper
│   ├── tests/                       # Test suite
│   └── .env                         # Single environment file
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

### Architecture Note

⚠️ **All runtime execution is managed from `langgraph-app/`**

- **Local execution**: run `langgraph-app/main.py`
- **Tests**: run the suite from `langgraph-app/tests/`
- **Deployment**: LangGraph loads from `langgraph-app/src/agent/` directly

## ⚙️ Setup

### 1. Clone and Install

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate              # Windows
# source .venv/bin/activate         # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy the environment template and add your API keys:

```bash
# Copy template
cp .env.example .env

# Edit .env and add at least ONE API key
```

**Required:** At least one of the following API keys:
- **GROQ_API_KEY** - Get from: https://console.groq.com
- **GEMINI_API_KEY** - Get from: https://aistudio.google.com/app/apikey
- **OPENROUTER_API_KEY** - Get from: https://openrouter.ai/keys

**Optional Configuration:**
```bash
# Custom models (defaults provided if not specified)
GROQ_MODEL=llama-3.1-8b-instant
GEMINI_MODEL=gemini-1.5-flash
OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct:free

# Retry behavior
VALIDATION_MAX_ATTEMPTS=5
```

See [.env.example](.env.example) for full configuration options.
GEMINI_MODEL=gemini-1.5-flash
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct

# LangSmith tracing (optional)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=company-intelligence
```

### 3. Verify Metadata File

The validation/retry rule engine loads field definitions from:
```
langgraph/meta_data_complete.json
```

This file contains the 163 parameter definitions used to validate provider outputs and drive retry passes for failed fields.

Optional retry tuning:
```bash
VALIDATION_MAX_ATTEMPTS=5
```

## 🎯 Usage

### Local Execution (CLI)

```bash
# Research a specific company
cd langgraph-app
python main.py "Google"

# Results are saved to Excel automatically
# Output: company_data_Google.xlsx
```

### LangSmith Studio (Interactive)

```bash
cd langgraph-app
langgraph dev
```

Then open the LangSmith Studio UI and input company names dynamically for real-time tracing and visualization.

### Programmatic Usage

```python
from agent.app import build_graph

graph = build_graph()
result = graph.invoke({
    "company_name": "Microsoft",
    "records": {},
    "result": {}
})

# Access results
consolidated = result["result"]["consolidated"]          # Best values for all fields
records = result["result"]["records"]                   # Original provider responses
selected_by_field = result["result"]["selected_by_field"]  # Attribution (which provider won each field)
errors = result["result"]["errors"]                     # Any failures
```

## 📊 Output Structure

### Consolidated Output

All 130+ metadata fields merged with best-of-breed values selected from providers:

```json
{
  "consolidated": {
    "Company Name": "OpenAI",
    "Year of Incorporation": "2015",
    "Headquarters Location": "San Francisco, CA",
    "CEO Name": "Sam Altman",
    "Employee Count": "1500-2000",
    "Official Website": "https://openai.com",
    ...
  },
  "records": {
    "groq": { ... },      // Full Groq response
    "gemini": { ... },    // Full Gemini response
    "openrouter": { ... } // Full OpenRouter response
  },
  "selected_by_field": {
    "Company Name": {
      "provider": "gemini",
      "score": 95,
      "value": "OpenAI"
    },
    "Year of Incorporation": {
      "provider": "groq",
      "score": 88,
      "value": "2015"
    },
    ...
  },
  "errors": {}
}
```

## 🧬 Rule-Based Consolidation System

The intelligent consolidation uses **parameter-specific validation rules** instead of generic scoring.

### How Scoring Works

For each field, all provider values are scored 0-100 based on:

1. **Type Validation** (+10 points if correct type)
2. **Format Validation** (+10 points if matches expected format)
3. **Pattern Matching** (+10 points if matches regex pattern)
4. **Enum Validation** (+10 points if matches allowed values)
5. **Length Validation** (0-10 points based on min/max length)
6. **Range Validation** (+5 points if within numeric range)
7. **Content Quality** (0-10 points for substance, penalizes placeholders)
8. **Base Score** (+50 points just for providing a value)

**Penalties:**
- Placeholder values ("unknown", "n/a", "none", "tbd", "todo"): -20 points

### Example: Scoring Year of Incorporation

```
Provider A: "2015"   → Type ✓(+10) Format ✓(+10) Pattern ✓(+10) Range ✓(+5) Base(+50) = 85
Provider B: "unknown" → Base(+50) Placeholder(-20) = 30
Provider C: "2015-2016" → Type ✗ Format ✗(-20) = Invalid, score 0

Winner: Provider A (85 points)
```

## 📋 Metadata Schema (130+ Fields)

The system generates comprehensive company metadata organized by category:

### Business Fundamentals (30+ fields)
Company Name, Logo URL, Category, Industry, Founded Year, Headquarters Location, Office Locations, Website, Employee Count, Summary, Overview, Value Proposition, Competitive Positioning, Business Model

### Financial Metrics (20+ fields)
Annual Revenue, Valuation, Profitability Status, Funding Stage, Capital Raised, Number of Funding Rounds, Latest Funding Amount, Latest Funding Date, Runway (months), Revenue Growth Rate, Market Size (TAM), Market Size (SAM), Market Size (SOM), Customer Acquisition Cost

### Market Intelligence (25+ fields)
Key Competitors, Differentiation Strategy, Top 5 Customers, Major Partnerships, Target Market Segments, Customer Demographics, Market Positioning, Industry Trends, Regulatory Environment, Industry Associations

### Culture & People (30+ fields)
Work Culture, Compensation Level, Benefits, Remote/Hybrid Policy, DEI Initiatives, Employee Satisfaction Score, Retention Rate, Hiring Plans, Training Programs, Company Values, Leadership Philosophy

### Technology & Innovation (15+ fields)
Technology Stack, Open Source Usage, R&D Investment, Product Roadmap, Innovation Strategy, Patents, Intellectual Property, AI/ML Capabilities, Cloud Infrastructure, DevOps Practices

### Governance & Risk (10+ fields)
Leadership Team, Board Composition, Legal Issues, Regulatory Compliance, Data Privacy Practices, Cybersecurity Posture, Macro Economic Risks, Geopolitical Risks, Environmental Impact, Social Impact

## 🛠️ Configuration

### Environment Variables (.env)

```bash
# Groq Configuration
GROQ_API_KEY=your_key_here
GROQ_MODEL=mixtral-8x7b-32768  # or other Groq models

# Gemini Configuration
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash   # free tier

# OpenRouter Configuration
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct

# LangSmith (optional)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key_here
LANGCHAIN_PROJECT=company-intelligence
```

### Model Selection Logic

Each provider has a primary model with automatic fallback:

- **Groq**: `mixtral-8x7b-32768` → fallback to `llama-3-70b-versatile`
- **Gemini**: `gemini-1.5-flash` → fallback to `gemini-pro`
- **OpenRouter**: `meta-llama/llama-3-8b-instruct` → fallback to other free tier models

## 🧪 Testing

All test files import from the production `langgraph-app/src/agent/` directory:

```bash
# Run full integration test
python tests/test_full_graph.py

# Run quick validation
python tests/simple_test.py

# Run unit tests (if using pytest)
pytest tests/unit_tests/

# Demo the consolidation scoring system
python tests/demo_consolidation_rules.py
```

### Test File Structure

- `tests/unit_tests/` - Individual component tests
- `tests/integration_tests/` - Full graph execution tests
- `tests/test_*.py` - Standalone test scripts
- `tests/debug_*.py` - Debugging utilities

## 🔧 Troubleshooting

### Issue: Missing Dependencies
```bash
# Reinstall requirements
pip install -r requirements.txt

# Or upgrade specific packages
pip install langchain langraph lmeh -U
```

### Issue: API Key Errors

Verify `.env` file is in the correct location (both root and `langgraph-app/` for deployment):
```bash
# Check if .env exists
ls -la .env           # Linux/Mac
dir .env             # Windows

# Check content (without showing key values)
grep -E "^[A-Z_]+" .env
```

### Issue: Schema File Not Found

If you see warnings about missing `schema_validation.json`:
1. Ensure the file exists at: `C:\Users\nnand\Desktop\schema_validation.json`
2. System will automatically fall back to generic scoring if file is missing
3. To use rule-based scoring, create/restore the schema file

### Issue: Low Quality Results

Check that:
1. At least one provider API key is configured and valid
2. You have sufficient API credits/quota
3. Network connectivity to provider APIs
4. LangSmith tracing isn't causing delays (optional feature)

### Issue: Excel Export Fails

Verify:
1. `openpyxl` is installed: `pip install openpyxl`
2. Output directory is writable
3. No existing Excel files are open (prevents overwrite on Windows)

## 📈 Development Workflow

### Adding a New LLM Provider

1. Create new file: `langgraph-app/src/agent/models/provider_name.py`
2. Implement provider function following pattern in existing models (groq.py, gemini.py, etc.)
3. Import in `langgraph-app/src/agent/app.py`
4. Add to `build_graph()` parallel execution
5. Add configuration to `.env` template

### Customizing Consolidation Rules

Rules are defined in `schema_validation.json` and loaded by `ConsolidationRuleSet`:

```python
# Access rules programmatically
from agent.consolidation_rules import ConsolidationRuleSet

rules = ConsolidationRuleSet.load_rules_from_schema_file()
field_rule = rules.rules["Company Name"]
score = field_rule.score("OpenAI")  # Returns 0-100
```

### Modifying Prompts

Edit prompt templates in `langgraph-app/src/agent/prompts/`:

- `system.txt` - System prompt with schema definition
- `user.txt` - User prompt template with field enumeration

## 📝 License

See LICENSE file for details.

## 🤝 Contributing

1. Create feature branch from main development
2. Test changes against all providers (Groq, Gemini, OpenRouter)
3. Verify rule-based consolidation scoring on test data
4. Update documentation if adding new fields or providers
5. Ensure tests pass before submitting changes

## 📚 Additional Resources

- **LangGraph**: https://langchain-ai.github.io/langgraph/
- **LangChain**: https://python.langchain.com/
- **Groq**: https://groq.com/
- **Google Gemini**: https://ai.google.dev/
- **OpenRouter**: https://openrouter.ai/

---

**Built with LangGraph, LangChain, and powered by Groq, Gemini, and OpenRouter**

**Last Updated**: December 2024
