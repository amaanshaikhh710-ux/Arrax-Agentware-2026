"""ARRAX AI - Gemini Connectivity Diagnostic Script.
Uses environment variable GENAI_API_KEY to test connection without exposing secrets.
"""
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GENAI_API_KEY", "").strip()

if not api_key:
    print("[WARN] GENAI_API_KEY is not set in environment or .env file.")
else:
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        response = client.models.generate_content(
            model=model_name,
            contents="Say 'ARRAX Online' in 2 words."
        )
        print("[SUCCESS] Gemini response:", response.text.strip())
    except Exception as exc:
        print("[ERROR] Gemini connection failed:", exc)
