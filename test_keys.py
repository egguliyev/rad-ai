from dotenv import load_dotenv
import os

load_dotenv()

anthropic_key = os.getenv("ANTHROPIC_API_KEY")
openai_key = os.getenv("OPENAI_API_KEY")

print("=== API Key Check ===")
print("")
print("Anthropic key:", "✓ Found" if anthropic_key and anthropic_key.startswith("sk-ant") else "✗ Missing or invalid")
print("OpenAI key:", "✓ Found" if openai_key and openai_key.startswith("sk-") else "✗ Missing or invalid")
print("")

# Show first/last few characters (safe to share)
if anthropic_key:
    print(f"Anthropic: {anthropic_key[:12]}...{anthropic_key[-4:]}")
if openai_key:
    print(f"OpenAI: {openai_key[:8]}...{openai_key[-4:]}")
