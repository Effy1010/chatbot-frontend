import logging
from typing import List, Dict, Any
import httpx
from app import config

logger = logging.getLogger(__name__)

async def get_conversation_history(account_id: int, conversation_id: int, limit: int = 8) -> List[Dict[str, str]]:
    """
    Simulates retrieving the message history of a conversation.
    Returns the last `limit` messages in a format compatible with Ollama:
    [{"role": "user"|"assistant", "content": "..."}]

    TODO: When ready to connect to Chatwoot, uncomment the production block below.
    """
    logger.info(f"Retrieving simulated conversation history for conv_id={conversation_id}, limit={limit}")
    
    # Mock/Skeleton implementation
    mock_history = [
        {"role": "user", "content": "Hola, ¿cuáles son los requisitos de inscripción?"},
        {"role": "assistant", "content": "Hola. Para la inscripción necesitas: Acta de nacimiento, Certificado de bachillerato y CURP."},
        {"role": "user", "content": "Entendido. ¿Cuál es el costo del semestre?"},
        {"role": "assistant", "content": "El costo del semestre actual es de $3,500 MXN para alumnos nacionales."}
    ]
    
    # Return a slice matching the limit, ordered chronologically (oldest to newest)
    return mock_history[-limit:]

    # =========================================================================
    # PRODUCTION CODE (Uncomment and configure when ready to use Chatwoot API)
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
    #             # Chatwoot returns messages in reverse chronological order (newest first).
    #             # We filter out system messages, extract 'content', map message_type,
    #             # and reverse them to feed Ollama in chronological order.
    #             raw_messages = data.get("payload", [])
    #             formatted_messages = []
    #             
    #             for msg in raw_messages:
    #                 # Skip system messages or empty messages
    #                 if msg.get("content") is None or msg.get("message_type") == 2:
    #                     continue
    #                 
    #                 # message_type: 0 is incoming (user), 1 is outgoing (assistant/bot)
    #                 role = "user" if msg.get("message_type") == 0 else "assistant"
    #                 formatted_messages.append({
    #                     "role": role,
    #                     "content": msg.get("content")
    #                 })
    #             
    #             # Limit and reverse to have chronological order
    #             formatted_messages = formatted_messages[:limit]
    #             formatted_messages.reverse()
    #             return formatted_messages
    #         else:
    #             logger.error(f"Error fetching Chatwoot history: {response.status_code} - {response.text}")
    #             return []
    # except Exception as e:
    #     logger.error(f"Exception while calling Chatwoot API: {e}")
    #     return []


async def send_message(account_id: int, conversation_id: int, content: str) -> bool:
    """
    Sends a message response back to the Chatwoot conversation.
    Uses POST /api/v1/accounts/{account_id}/conversations/{conversation_id}/messages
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

    logger.info(f"Sending message to Chatwoot conversation {conversation_id} in account {account_id}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=120.0)
            if response.status_code in [200, 201]:
                logger.info(f"Successfully posted response to Chatwoot for conv_id={conversation_id}")
                return True
            else:
                logger.error(f"Failed to post to Chatwoot: {response.status_code} - {response.text}")
                return False
    except Exception as e:
        logger.error(f"Exception while posting to Chatwoot: {e}")
        return False
