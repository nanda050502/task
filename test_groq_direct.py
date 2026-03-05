import os
import sys
from dotenv import load_dotenv
from pathlib import Path

# Load env
load_dotenv()

# Setup path like the agent.py wrapper does
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Get config values directly
groq_api_key = os.getenv('GROQ_API_KEY')
groq_model = os.getenv('GROQ_MODEL')

print(f'API Key loaded: {groq_api_key[:20]}...{groq_api_key[-5:]} (len={len(groq_api_key)})')
print(f'Model loaded: {groq_model}')
print()

# Now try to build the Groq LLM as the workflow does
from agent.models.groq import build_groq_llm

print('Building Groq LLM...')
try:
    llm = build_groq_llm(api_key=groq_api_key, model=groq_model)
    print(f'✓ LLM created: {llm}')
    
    # Try to invoke it
    print('\nTesting LLM invocation...')
    from langchain_core.messages import HumanMessage
    
    result = llm.invoke([HumanMessage(content="Say hello")])
    print(f'✓ LLM response: {result.content}')
    
except Exception as e:
    print(f'✗ Error: {type(e).__name__}')
    print(f'✗ Message: {str(e)}')
    import traceback
    traceback.print_exc()
