import os, random, string, requests
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["60 per minute"])

WORKER_URL = os.getenv('WORKER_URL')  # https://your-worker.workers.dev
DOMAIN = "gianagni.my.id"

def random_local():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/create", methods=["POST"])
def api_create():
    data = request.get_json(silent=True) or {}
    local = data.get('local', '').strip()
    
    # Validasi kalau custom
    import re
    if local:
        if not re.match(r'^[a-z0-9._-]+$', local):
            return jsonify({"error": "Nama tidak valid"}), 400
    else:
        local = random_local()
    
    email = f"{local}@{DOMAIN}"
    try:
        requests.post(f"{WORKER_URL}/api/register?email={email}", timeout=10)
    except:
        pass
    return jsonify({"email": email})

@app.route("/api/inbox")
def api_inbox():
    email = request.args.get("email")
    if not email:
        return jsonify({"error": "Email tidak ditemukan"}), 404
    try:
        resp = requests.get(f"{WORKER_URL}/api/inbox?email={email}", timeout=10)
        return jsonify(resp.json())
    except:
        return jsonify({"error": "Gagal mengambil inbox"}), 502

@app.route("/api/message/<msg_id>")
def api_message(msg_id):
    email = request.args.get("email")
    if not email:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        resp = requests.get(f"{WORKER_URL}/api/message?email={email}&id={msg_id}", timeout=10)
        return jsonify(resp.json())
    except:
        return jsonify({"error": "Message not found"}), 404

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)