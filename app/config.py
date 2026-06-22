import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Server configurations
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))

# Chatwoot configurations
# Chatwoot local url inside the Docker network or server
CHATWOOT_API_URL = os.getenv("CHATWOOT_API_URL", "http://10.50.80.245:3003").rstrip("/")
CHATWOOT_ACCESS_TOKEN = os.getenv("CHATWOOT_ACCESS_TOKEN", "mock_chatwoot_access_token")

# Ollama configurations
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://g3-ollama:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:mini")

# System Prompt for the AI Chatbot
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "Eres un asistente virtual institucional para la universidad. Responde de manera formal, precisa y servicial a las dudas de los estudiantes y personal académico.",
)
