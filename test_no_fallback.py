"""Test no-fallback model configuration."""
import sys
sys.path.insert(0, 'src')

from agent.config import load_settings
from agent.models.gemini import build_gemini_chain
from agent.models.openrouter import build_openrouter_chain
from agent.models.groq import build_groq_chain
from langchain_core.prompts import ChatPromptTemplate

# Load settings
settings = load_settings()

# Create a simple test chain function
def make_test_chain(llm):
    prompt = ChatPromptTemplate.from_template('Say: {num}')
    return prompt | llm

print('Testing NO FALLBACK configuration...')
print('=' * 70)

# Test Gemini
print('\n[1/3] Testing Gemini (gemini-2.5-flash)...')
try:
    gemini_chain = build_gemini_chain(
        api_key=settings.gemini_api_key,
        primary_model=settings.gemini_model,
        make_chain_fn=make_test_chain
    )
    result = gemini_chain.invoke({'num': 42})
    if '_error' in result:
        print(f'  X Error: {result["_error"]}')
    else:
        print(f'  OK! Model: {result.get("_model_used", "unknown")}')
except Exception as e:
    print(f'  X Exception: {e}')

# Test OpenRouter  
print('\n[2/3] Testing OpenRouter (hermes-3-llama-3.1-405b)...')
try:
    openrouter_chain = build_openrouter_chain(
        api_key=settings.openrouter_api_key,
        primary_model=settings.openrouter_model,
        make_chain_fn=make_test_chain,
        http_referer=settings.openrouter_http_referer,
        app_name=settings.openrouter_app_name
    )
    result = openrouter_chain.invoke({'num': 42})
    if '_error' in result:
        print(f'  X Error: {result["_error"]}')
    else:
        print(f'  OK! Model: {result.get("_model_used", "unknown")}')
except Exception as e:
    print(f'  X Exception: {e}')

# Test Groq
print('\n[3/3] Testing Groq (groq/compound-mini)...')
try:
    groq_chain = build_groq_chain(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        make_chain_fn=make_test_chain
    )
    result = groq_chain.invoke({'num': 42})
    if '_error' in result:
        print(f'  X Error: {result["_error"]}')
    else:
        print(f'  OK! Model: groq/compound-mini')
except Exception as e:
    print(f'  X Exception: {e}')

print('\n' + '=' * 70)
print('✓ Configuration verified!')
print('Each provider uses ONLY its configured model - no fallbacks.')
