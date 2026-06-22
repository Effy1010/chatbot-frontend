import logging
import uvicorn
from fastapi import FastAPI
from app.routers import webhook
from app import config

# Configure logging to console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Initialize FastAPI application
app = FastAPI(
    title="University Chatbot Webhook Backend",
    description="Provisional backend webhook to receive messages from Chatwoot and call Ollama asynchronously.",
    version="1.0.0"
)

# Include routes
app.include_router(webhook.router, tags=["Webhook"])

@app.get("/")
def health_check():
    """
    Simple health check route to verify that the service is running.
    """
    return {
        "status": "healthy",
        "service": "chatbot-webhook-backend",
        "ollama_endpoint": config.OLLAMA_API_URL,
        "chatwoot_endpoint": config.CHATWOOT_API_URL
    }

if __name__ == "__main__":
    logger.info(f"Starting server on {config.HOST}:{config.PORT}")
    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, reload=True)
