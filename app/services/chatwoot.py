import logging
from typing import List, Dict, Any
import httpx
from app import config

logger = logging.getLogger(__name__)

async def get_conversation_history(account_id: int, conversation_id: int, limit: int = 8) -> List[Dict[str, str]]:
    """
    Simula la obtención del historial de mensajes de una conversación.
    Devuelve los últimos `limit` mensajes en un formato compatible con Ollama:
    [{"role": "user"|"assistant", "content": "..."}]

    TODO: Cuando esté listo para conectarse a Chatwoot, descomenta el bloque de producción a continuación.
    """
    logger.info(f"Obteniendo historial de conversación simulada para conv_id={conversation_id}, limit={limit}")
    
    # Implementación simulada/esqueleto
    mock_history = [
        {"role": "user", "content": "Hola, ¿cuáles son los requisitos de inscripción?"},
        {"role": "assistant", "content": "Hola. Para la inscripción necesitas: Acta de nacimiento, Certificado de bachillerato y CURP."},
        {"role": "user", "content": "Entendido. ¿Cuál es el costo del semestre?"},
        {"role": "assistant", "content": "El costo del semestre actual es de $3,500 MXN para alumnos nacionales."}
    ]
    
    # Devolver un corte que coincida con el límite, ordenado cronológicamente (más antiguo a más nuevo)
    return mock_history[-limit:]

    # =========================================================================
    # CÓDIGO DE PRODUCCIÓN (Descomenta y configura cuando esté listo para usar la API de Chatwoot)
    # =========================================================================
    # url = f"{config.CHATWOOT_API_URL}/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
    # headers = {
    #     "api_access_token": config.CHATWOOT_ACCESS_TOKEN,
    #     "Content-Type": "application/json"
    # }
    #
    # try:
    #     async with httpx.AsyncClient() as client:
    #         response = await client.get(url, headers=headers, timeout=10.0)
    #         if response.status_code == 200:
    #             data = response.json()
    #             # Chatwoot devuelve mensajes en orden cronológico inverso (más nuevo primero).
    #             # Filtramos mensajes del sistema, extraemos 'content', mapeamos message_type,
    #             # y los invertimos para alimentar a Ollama en orden cronológico.
    #             raw_messages = data.get("payload", [])
    #             formatted_messages = []
    #
    #             for msg in raw_messages:
    #                 # Omitir mensajes del sistema o vacíos
    #                 if msg.get("content") is None or msg.get("message_type") == 2:
    #                     continue
    #
    #                 # message_type: 0 es entrante (usuario), 1 es saliente (asistente/bot)
    #                 role = "user" if msg.get("message_type") == 0 else "assistant"
    #                 formatted_messages.append({
    #                     "role": role,
    #                     "content": msg.get("content")
    #                 })
    #
    #             # Limitar e invertir para tener orden cronológico
    #             formatted_messages = formatted_messages[:limit]
    #             formatted_messages.reverse()
    #             return formatted_messages
    #         else:
    #             logger.error(f"Error al obtener historial de Chatwoot: {response.status_code} - {response.text}")
    #             return []
    # except Exception as e:
    #     logger.error(f"Excepción mientras se llamaba a la API de Chatwoot: {e}")
    #     return []


async def send_message(account_id: int, conversation_id: int, content: str) -> bool:
    """
    Envía una respuesta de mensaje de vuelta a la conversación de Chatwoot.
    Utiliza POST /api/v1/accounts/{account_id}/conversations/{conversation_id}/messages
    """
    url = f"{config.CHATWOOT_API_URL}/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
    headers = {
        "api_access_token": config.CHATWOOT_ACCESS_TOKEN,
        "Content-Type": "application/json"
    }
    payload = {
        "content": content,
        "message_type": "outgoing",
        "private": False
    }

    logger.info(f"Enviando mensaje a la conversación de Chatwoot {conversation_id} en la cuenta {account_id}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=120.0)
            if response.status_code in [200, 201]:
                logger.info(f"Respuesta enviada exitosamente a Chatwoot para conv_id={conversation_id}")
                return True
            else:
                logger.error(f"Fallo al enviar a Chatwoot: {response.status_code} - {response.text}")
                return False
    except Exception as e:
        logger.error(f"Excepción mientras se enviaba a Chatwoot: {e}")
        return False
