import os, random, string, requests, re
from flask import Flask, render_template, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["30 per minute"])

DOMAIN = "gianagni.my.id"

def get_worker_headers():
    return {
        'X-Worker-Token': os.getenv('WORKER_TOKEN'),
        'Content-Type': 'application/json'
    }

def get_worker_url():
    return os.getenv('WORKER_URL')

def random_local():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))

@app.after_request
def set_security_headers(response):
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; "
        "frame-ancestors 'none';"
    )
    return response

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/create", methods=["POST"])
@limiter.limit("10 per minute")
def api_create():
    data = request.get_json(silent=True) or {}
    local = data.get('local', '').strip().lower()
    if local:
        if not re.match(r'^[a-z0-9._-]{1,30}$', local):
            return jsonify({"error": "Nama tidak valid"}), 400
    else:
        local = random_local()
    email = f"{local}@{DOMAIN}"
    try:
        requests.post(f"{get_worker_url()}/api/register?email={email}", headers=get_worker_headers(), timeout=10)
    except:
        pass
    return jsonify({"email": email})

@app.route("/api/inbox")
@limiter.limit("60 per minute")
def api_inbox():
    email = request.args.get("email", "").strip()
    if not email:
        return jsonify({"error": "Email tidak valid"}), 400
    try:
        resp = requests.get(f"{get_worker_url()}/api/inbox?email={email}", headers=get_worker_headers(), timeout=10)
        return jsonify(resp.json())
    except:
        return jsonify({"error": "Gagal mengambil inbox"}), 502

@app.route("/api/message/<msg_id>")
@limiter.limit("60 per minute")
def api_message(msg_id):
    email = request.args.get("email", "").strip()
    if not email:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        resp = requests.get(f"{get_worker_url()}/api/message?email={email}&id={msg_id}", headers=get_worker_headers(), timeout=10)
        return jsonify(resp.json())
    except:
        return jsonify({"error": "Message not found"}), 404

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)