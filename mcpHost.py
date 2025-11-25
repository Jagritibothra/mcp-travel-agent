# mcpHost.py
import json, logging, os
from pathlib import Path
from flask import Flask, request, jsonify

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcpHost")

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "mock-data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

USERS_FILE = DATA_DIR / "users.json"
TRIPS_FILE = DATA_DIR / "trips.json"

def _read_json(p: Path):
    if not p.exists():
        return []
    try:
        with p.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as e:
        logger.exception("read_json")
        return []

def _write_json(p: Path, data):
    with p.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)

def read_user_by_id(userId: str):
    users = _read_json(USERS_FILE)
    return next((u for u in users if u.get("userId") == userId), {})

def save_user_record(user: dict):
    users = _read_json(USERS_FILE)
    existing = next((u for u in users if u.get("userId") == user.get("userId")), None)
    if existing:
        users[users.index(existing)] = user
    else:
        users.append(user)
    _write_json(USERS_FILE, users)
    return {"status": "success"}

def persist_trip_record(userId: str, itinerary: dict, meta: dict):
    trips = _read_json(TRIPS_FILE)
    new_trip = {"userId": userId, "itinerary": itinerary, "meta": meta or {}}
    trips.append(new_trip)
    _write_json(TRIPS_FILE, trips)
    return {"status": "success", "trip": new_trip}

app = Flask("mcpHost")

@app.get("/health")
def health():
    return jsonify({"status":"ok", "service":"mcpHost"})

@app.post("/tool/persistItinerary")
def persist_itinerary():
    body = request.get_json(force=True, silent=True) or {}
    userId = body.get("userId")
    itinerary = body.get("itinerary")
    meta = body.get("meta", {})
    if not userId or not itinerary:
        return jsonify({"status":"error","message":"Missing userId or itinerary"}), 400
    res = persist_trip_record(userId, itinerary, meta)
    return jsonify(res)

@app.post("/tool/saveUser")
def save_user():
    body = request.get_json(force=True, silent=True) or {}
    if not body.get("userId"):
        return jsonify({"status":"error","message":"Missing userId"}), 400
    res = save_user_record(body)
    return jsonify(res)

@app.get("/tool/getUser")
def get_user():
    userId = request.args.get("userId")
    if not userId:
        return jsonify({"status":"error","message":"Missing userId"}), 400
    user = read_user_by_id(userId)
    if not user:
        return jsonify({"status":"error","message":"Not found"}), 404
    return jsonify({"status":"success","user":user})

if __name__ == "__main__":
    port = int(os.getenv("MCP_PORT", "8600"))
    logger.info(f"Starting MCP host on port {port}")
    app.run(host="0.0.0.0", port=port)
