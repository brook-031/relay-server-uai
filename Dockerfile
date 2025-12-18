FROM python:3.11-slim

WORKDIR /app

# Copiar requirements e instalar
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY relay_server.py .

# Expor porta
EXPOSE 5000

# Variáveis de ambiente
ENV PORT=5000
ENV RELAY_SECRET_KEY=uaiofertas2024

# Iniciar com eventlet
CMD ["python", "relay_server.py"]
