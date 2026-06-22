import logging
from typing import List, Dict
import httpx
from app import config

logger = logging.getLogger(__name__)

async def generate_chat_response(messages: List[Dict[str, str]]) -> str:
    """
    Envía el historial de chat formateado (incluyendo prompt del sistema) a la API de Ollama
    y devuelve la respuesta de texto generada por el modelo.
    
    Endpoint de Ollama: POST /api/chat
    """
    url = f"{config.OLLAMA_API_URL}/api/chat"
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }
    
    logger.info(f"Enviando historial de prompts a Ollama ({config.OLLAMA_MODEL}) en {url}")
    try:
        async with httpx.AsyncClient() as client:
            # Timeout alto porque la inferencia del modelo en CPU/GPU limitada puede tomar tiempo
            response = await client.post(url, json=payload, timeout=120.0)
            if response.status_code == 200:
                data = response.json()
                assistant_message = data.get("message", {}).get("content", "")
                logger.info("Respuesta recibida exitosamente de Ollama.")
                return assistant_message
            else:
                logger.error(f"Ollama devuelvió error: {response.status_code} - {response.text}")
                return "Disculpa, tengo problemas para procesar tu solicitud en este momento (Error de conexión con el LLM)."
    except Exception as e:
        logger.error(f"Excepción mientras se llamaba a la API de Ollama: {e}")
        return "Disculpa, ocurrió un error inesperado al procesar tu solicitud."
