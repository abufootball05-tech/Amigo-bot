import os
from dotenv import load_dotenv
load_dotenv('.env')
os.environ.pop('GOOGLE_API_KEY', None)
from google import genai

try:
    client = genai.Client(api_key=os.environ.get('GEMINI_API_KEY'))
    models = client.models.list()
    supported = [m.name for m in models]
    for model in supported:
        if 'gemini' in model.lower():
            print(f"FOUND_MODEL: {model}")
except Exception as e:
    print(f"ERROR: {e}")
