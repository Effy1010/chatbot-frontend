import os
from dotenv import load_dotenv

# Cargar variables de entorno del archivo .env si existe
load_dotenv()

# Configuraciones del servidor
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))

# Configuraciones de Chatwoot
# URL local de Chatwoot dentro de la red Docker o servidor
CHATWOOT_API_URL = os.getenv("CHATWOOT_API_URL", "http://10.50.80.245:3003").rstrip("/")
CHATWOOT_ACCESS_TOKEN = os.getenv("CHATWOOT_ACCESS_TOKEN", "mock_chatwoot_access_token")

# Configuraciones de Ollama
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://g3-ollama:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:mini")

# Instrucción del sistema para el chatbot de IA
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "Eres un asistente virtual institucional para la universidad. Responde de manera formal, precisa y servicial a las dudas de los estudiantes y personal académico.",
)
