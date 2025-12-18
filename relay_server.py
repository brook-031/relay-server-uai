"""
Servidor Relay para WhatsApp Webhook.

Recebe webhooks da Evolution API e repassa para clientes conectados via WebSocket.
Para deploy no EasyPanel/Docker.
"""

import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Criar app Flask
app = Flask(__name__)
CORS(app)

# Chave secreta para autenticação (defina via variável de ambiente)
SECRET_KEY = os.environ.get("RELAY_SECRET_KEY", "uaiofertas2024")

# Configurar SocketIO
socketio = SocketIO(
    app, 
    cors_allowed_origins="*",
    async_mode='eventlet',
    ping_timeout=60,
    ping_interval=25
)

# Estatísticas
stats = {
    "webhooks_received": 0,
    "messages_relayed": 0,
    "connected_clients": 0,
    "last_webhook": None,
    "started_at": datetime.now().isoformat()
}


# ========================
# ENDPOINTS HTTP
# ========================

@app.route("/", methods=["GET"])
def index():
    """Página inicial com status."""
    return jsonify({
        "service": "WhatsApp Webhook Relay",
        "status": "online",
        "stats": stats
    })


@app.route("/health", methods=["GET"])
def health():
    """Health check para load balancers."""
    return "OK", 200


@app.route("/webhook/whatsapp", methods=["POST"])
def handle_webhook():
    """
    Recebe webhook da Evolution API e repassa via WebSocket.
    """
    try:
        data = request.get_json(force=True, silent=True)
        
        if not data:
            return jsonify({"status": "error", "message": "No data"}), 400
        
        # Atualizar estatísticas
        stats["webhooks_received"] += 1
        stats["last_webhook"] = datetime.now().isoformat()
        
        # Extrair informações básicas para log
        event = data.get("event", "unknown")
        instance = data.get("instance", "unknown")
        
        logger.info(f"📨 Webhook recebido: {event} de {instance}")
        
        # Emitir para todos os clientes conectados
        socketio.emit("whatsapp_message", data)
        stats["messages_relayed"] += 1
        
        return jsonify({"status": "ok", "relayed": True}), 200
        
    except Exception as e:
        logger.error(f"❌ Erro no webhook: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/webhook/whatsapp", methods=["GET"])
def webhook_info():
    """Info sobre o webhook."""
    return jsonify({
        "endpoint": "/webhook/whatsapp",
        "method": "POST",
        "description": "Recebe webhooks da Evolution API",
        "stats": {
            "received": stats["webhooks_received"],
            "relayed": stats["messages_relayed"]
        }
    })


# ========================
# EVENTOS WEBSOCKET
# ========================

@socketio.on("connect")
def handle_connect():
    """Cliente conectou."""
    stats["connected_clients"] += 1
    logger.info(f"✅ Cliente conectado. Total: {stats['connected_clients']}")
    emit("status", {"connected": True, "message": "Conectado ao relay!"})


@socketio.on("disconnect")
def handle_disconnect():
    """Cliente desconectou."""
    stats["connected_clients"] = max(0, stats["connected_clients"] - 1)
    logger.info(f"❌ Cliente desconectou. Total: {stats['connected_clients']}")


@socketio.on("authenticate")
def handle_auth(data):
    """Autenticação opcional do cliente."""
    secret = data.get("secret", "")
    if secret == SECRET_KEY:
        emit("auth_result", {"success": True})
        logger.info("🔐 Cliente autenticado com sucesso")
    else:
        emit("auth_result", {"success": False, "message": "Chave inválida"})
        logger.warning("⚠️ Tentativa de autenticação com chave inválida")


@socketio.on("ping")
def handle_ping():
    """Responde a ping do cliente."""
    emit("pong", {"time": datetime.now().isoformat()})


# ========================
# INICIALIZAÇÃO
# ========================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"🚀 Iniciando relay server na porta {port}")
    socketio.run(app, host="0.0.0.0", port=port, debug=False)
