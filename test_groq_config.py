import os
from dotenv import load_dotenv

load_dotenv()
groq_api_key = os.getenv('GROQ_API_KEY')
groq_model = os.getenv('GROQ_MODEL')

print('=== GROQ Configuration ===')
print(f'API Key: {groq_api_key[:20]}...{groq_api_key[-5:]}' if groq_api_key else 'Not set')
print(f'Model: {groq_model}')
print(f'Model has groq/ prefix: {groq_model.startswith("groq/") if groq_model else False}')

# Now test loading through the settings config
from src.agent.config import load_settings
settings = load_settings()

print('\n=== From Settings Class ===')
print(f'Settings groq_model: {settings.groq_model}')
print(f'Settings groq_api_key: {settings.groq_api_key[:20]}...{settings.groq_api_key[-5:]}' if settings.groq_api_key else 'Not set')
