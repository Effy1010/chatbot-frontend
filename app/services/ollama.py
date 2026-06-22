import logging
from typing import List, Dict
import httpx
from app import config

logger = logging.getLogger(__name__)

async def generate_chat_response(messages: List[Dict[str, str]]) -> str:
    """
    Sends the formatted chat history (including system prompt) to the Ollama API
    and returns the model's generated text response.
    
    Ollama endpoint: POST /api/chat
    """
    url = f"{config.OLLAMA_API_URL}/api/chat"
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }
    
    logger.info(f"Sending prompt history to Ollama ({config.OLLAMA_MODEL}) at {url}")
    try:
        async with httpx.AsyncClient() as client:
            # High timeout because model inference on CPU/limited GPU might take some time
            response = await client.post(url, json=payload, timeout=120.0)
            if response.status_code == 200:
                data = response.json()
                assistant_message = data.get("message", {}).get("content", "")
                logger.info("Successfully received response from Ollama.")
                return assistant_message
            else:
                logger.error(f"Ollama returned error: {response.status_code} - {response.text}")
                return "Disculpa, tengo problemas para procesar tu solicitud en este momento (Error de conexión con el LLM)."
    except Exception as e:
        logger.error(f"Exception while calling Ollama API: {e}")
        return "Disculpa, ocurrió un error inesperado al procesar tu solicitud."
