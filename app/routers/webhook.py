import logging
from fastapi import APIRouter, BackgroundTasks, Request, status
from app.services import chatwoot, ollama
from app import config

logger = logging.getLogger(__name__)

router = APIRouter()

async def process_bot_response(account_id: int, conversation_id: int, user_message: str, sender_name: str = "Estudiante"):
    """
    Background task to process the LLM response asynchronously.
    It retrieves history, constructs the prompt, calls Ollama, and sends the response.
    """
    logger.info(f"Background processing started for conversation {conversation_id} with student: {sender_name}")
    
    # 1. Retrieve the conversation history (last 8 messages)
    history = await chatwoot.get_conversation_history(
        account_id=account_id, 
        conversation_id=conversation_id, 
        limit=8
    )
    
    # 2. Build the messages list for Ollama
    messages = []
    
    # Customize system prompt with the student's name if logged in
    system_content = config.SYSTEM_PROMPT
    if sender_name and sender_name != "Estudiante":
        system_content += f"\n\nNOTA: Te estás comunicando con el estudiante '{sender_name}'. Salúdalo por su nombre de forma natural en tu primera interacción o de manera casual si es relevante."
        
    # Add system prompt
    messages.append({
        "role": "system",
        "content": system_content
    })
    
    # Add historical messages (avoiding duplication of the current user message if it is already present)
    for msg in history:
        # Simple check: if the last message in history is identical to the current user message,
        # we skip it to prevent duplicating the prompt's tail.
        if msg.get("content") == user_message and msg.get("role") == "user":
            continue
        messages.append({
            "role": msg.get("role", "user"),
            "content": msg.get("content", "")
        })
        
    # Add the current user message at the end
    messages.append({
        "role": "user",
        "content": user_message
    })
    
    # 3. Invoke Ollama API
    logger.info(f"Invoking Ollama for conversation {conversation_id}")
    bot_reply = await ollama.generate_chat_response(messages)
    
    # 4. Send response back to Chatwoot
    logger.info(f"Sending response back to Chatwoot for conversation {conversation_id}")
    success = await chatwoot.send_message(
        account_id=account_id,
        conversation_id=conversation_id,
        content=bot_reply
    )
    
    if success:
        logger.info(f"Successfully processed response for conversation {conversation_id}")
    else:
        logger.error(f"Failed to send response for conversation {conversation_id}")


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def chatwoot_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Main webhook entrypoint for Chatwoot events.
    Returns HTTP 200 immediately and processes the message in the background.
    """
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse webhook JSON payload: {e}")
        return {"status": "error", "message": "Invalid JSON"}

    event = payload.get("event")
    message_type = payload.get("message_type")
    
    # Check if the webhook event is a message created by a user (incoming)
    if event == "message_created" and message_type == "incoming":
        conversation = payload.get("conversation", {})
        account = payload.get("account", {})
        
        conversation_id = conversation.get("id")
        account_id = account.get("id")
        user_message = payload.get("content")
        
        if conversation_id and account_id and user_message:
            sender = payload.get("sender", {})
            sender_name = sender.get("name", "Estudiante")
            
            logger.info(f"Received incoming message from '{sender_name}' for conversation {conversation_id}")
            # Add async execution to background tasks to respond to Chatwoot immediately
            background_tasks.add_task(
                process_bot_response, 
                account_id, 
                conversation_id, 
                user_message,
                sender_name
            )
            return {"status": "received", "message": "Processing message in background"}
        else:
            logger.warning("Webhook payload is missing conversation_id, account_id, or message content")
            return {"status": "ignored", "message": "Incomplete payload"}
            
    # Ignore outgoing messages (sent by bot/agents) or other event types to avoid loops
    logger.debug(f"Ignoring event '{event}' of type '{message_type}'")
    return {"status": "ignored", "message": f"Event type '{event}' with message type '{message_type}' is not processed"}
