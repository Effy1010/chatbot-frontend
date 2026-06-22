FROM python:3.11-slim

WORKDIR /workspace

# Instalar dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY app/ ./app/

# Exponer puerto 5000
EXPOSE 5000

# Ejecutar servidor FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5000"]
