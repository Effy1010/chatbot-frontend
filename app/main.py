import logging
import uvicorn
from fastapi import FastAPI
from app.routers import webhook
from app import config

# Configurar registro en consola
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Inicializar aplicación FastAPI
app = FastAPI(
    title="Backend del Chatbot Universitario",
    description="Backend webhook provisional para recibir mensajes desde Chatwoot e invocar Ollama de forma asíncrona.",
    version="1.0.0"
)

# Incluir rutas
app.include_router(webhook.router, tags=["Webhook"])

@app.get("/")
def health_check():
    """
    Ruta simple de verificación de salud para confirmar que el servicio se está ejecutando.
    """
    return {
        "status": "healthy",
        "service": "chatbot-webhook-backend",
        "ollama_endpoint": config.OLLAMA_API_URL,
        "chatwoot_endpoint": config.CHATWOOT_API_URL
    }

if __name__ == "__main__":
    logger.info(f"Iniciando servidor en {config.HOST}:{config.PORT}")
    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, reload=True)
