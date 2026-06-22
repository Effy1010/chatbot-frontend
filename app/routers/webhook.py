import logging
from fastapi import APIRouter, BackgroundTasks, Request, status
from app.services import chatwoot, ollama
from app import config

logger = logging.getLogger(__name__)

router = APIRouter()

async def process_bot_response(account_id: int, conversation_id: int, user_message: str, sender_name: str = "Estudiante"):
    """
    Tarea de fondo para procesar la respuesta del LLM de forma asíncrona.
    Obtiene el historial, construye el prompt, invoca Ollama y envía la respuesta.
    """
    logger.info(f"Procesamiento en fondo iniciado para la conversación {conversation_id} con el estudiante: {sender_name}")
    
    # 1. Obtener el historial de la conversación (últimos 8 mensajes)
    history = await chatwoot.get_conversation_history(
        account_id=account_id, 
        conversation_id=conversation_id, 
        limit=8
    )
    
    # 2. Construir la lista de mensajes para Ollama
    messages = []
    
    # Personalizar el prompt del sistema con el nombre del estudiante si ha iniciado sesión
    system_content = config.SYSTEM_PROMPT
    if sender_name and sender_name != "Estudiante":
        system_content += f"\n\nNOTA: Te estás comunicando con el estudiante '{sender_name}'. Salúdalo por su nombre de forma natural en tu primera interacción o de manera casual si es relevante."
        
    # Añadir prompt del sistema
    messages.append({
        "role": "system",
        "content": system_content
    })
    
    # Añadir mensajes históricos (evitando duplicación del mensaje actual del usuario si ya está presente)
    for msg in history:
        # Verificación simple: si el último mensaje del historial es idéntico al mensaje actual del usuario,
        # lo omitimos para evitar duplicar el final del prompt.
        if msg.get("content") == user_message and msg.get("role") == "user":
            continue
        messages.append({
            "role": msg.get("role", "user"),
            "content": msg.get("content", "")
        })
        
    # Añadir el mensaje actual del usuario al final
    messages.append({
        "role": "user",
        "content": user_message
    })
    
    # 3. Invocar API de Ollama
    logger.info(f"Invocando Ollama para la conversación {conversation_id}")
    bot_reply = await ollama.generate_chat_response(messages)
    
    # 4. Enviar respuesta de vuelta a Chatwoot
    logger.info(f"Enviando respuesta de vuelta a Chatwoot para la conversación {conversation_id}")
    success = await chatwoot.send_message(
        account_id=account_id,
        conversation_id=conversation_id,
        content=bot_reply
    )
    
    if success:
        logger.info(f"Respuesta procesada exitosamente para la conversación {conversation_id}")
    else:
        logger.error(f"Fallo al enviar respuesta para la conversación {conversation_id}")


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def chatwoot_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Punto de entrada principal del webhook para eventos de Chatwoot.
    Devuelve HTTP 200 inmediatamente y procesa el mensaje en el fondo.
    """
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Fallo al analizar el payload JSON del webhook: {e}")
        return {"status": "error", "message": "JSON inválido"}

    event = payload.get("event")
    message_type = payload.get("message_type")
    
    # Verificar si el evento del webhook es un mensaje creado por un usuario (entrante)
    if event == "message_created" and message_type == "incoming":
        conversation = payload.get("conversation", {})
        account = payload.get("account", {})
        
        conversation_id = conversation.get("id")
        account_id = account.get("id")
        user_message = payload.get("content")
        
        if conversation_id and account_id and user_message:
            sender = payload.get("sender", {})
            sender_name = sender.get("name", "Estudiante")
            
            logger.info(f"Mensaje entrante recibido de '{sender_name}' para la conversación {conversation_id}")
            # Añadir ejecución asíncrona a tareas de fondo para responder a Chatwoot inmediatamente
            background_tasks.add_task(
                process_bot_response, 
                account_id, 
                conversation_id, 
                user_message,
                sender_name
            )
            return {"status": "received", "message": "Procesando mensaje en fondo"}
        else:
            logger.warning("El payload del webhook no tiene conversation_id, account_id o contenido del mensaje")
            return {"status": "ignored", "message": "Payload incompleto"}
            
    # Ignorar mensajes salientes (enviados por bot/agentes) u otros tipos de eventos para evitar bucles
    logger.debug(f"Ignorando evento '{event}' de tipo '{message_type}'")
    return {"status": "ignored", "message": f"El tipo de evento '{event}' con tipo de mensaje '{message_type}' no se procesa"}
