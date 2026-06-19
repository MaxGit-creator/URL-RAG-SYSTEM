# test_embed.py
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# List all available models
print("Available embedding models:\n")
for model in client.models.list():
    if "embed" in model.name.lower():
        print(f"  → {model.name}")