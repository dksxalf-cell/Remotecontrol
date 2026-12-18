from flask import Flask, request, jsonify
import time, os

app = Flask(__name__)
TOKEN = "vero-token-12345"

DEVICES = {}
QUEUE = {}
LOGS = []
LOC = {}

def auth():
    return request.args.get("t") == TOKEN

@app.route("/")
def home():
    return "RemoteControl Server Online ✅"

@app.route("/register", methods=["POST"])
def register():
    d = request.json or {}
    if d.get("token") != TOKEN: return jsonify({"error":"no"}), 403
    did = d.get("device_id","")
    nomor = d.get("nomor","")
    if not did: return jsonify({"error":"bad"}), 400
    DEVICES[did] = {"nomor": nomor, "last_seen": time.time(), "locked": False}
    DEVICES[nomor] = did
    return jsonify({"ok": True, "device_id": did})

@app.route("/cmd")
def cmd():
    if not auth(): return "err", 403
    tgt = request.args.get("target","").strip()
    c = request.args.get("cmd","")
    arg = request.args.get("arg","")
    if c not in ("lock","unlock","flash_on","flash_off","vibrate","silent","toast","location"):
        return "bad", 400
    did = DEVICES.get(tgt)
    if not did or not isinstance(did, str):
        return "device not registered", 404
    QUEUE.setdefault(did, []).append({"cmd": c, "arg": arg})
    return f"queued {c}"

@app.route("/poll")
def poll():
    if not auth(): return jsonify({"error":"no"}), 403
    did = request.args.get("id","")
    if did in DEVICES and isinstance(DEVICES[did], dict):
        DEVICES[did]["last_seen"] = time.time()
    cmds = QUEUE.get(did, [])
    QUEUE[did] = []
    return jsonify({"commands": cmds})

@app.route("/report", methods=["POST"])
def report():
    d = request.json or {}
    if d.get("token") != TOKEN: return jsonify({"error":"no"}), 403
    if d.get("type") == "location":
        LOC[d.get("id","")] = d
    else:
        LOGS.append(d)
    return jsonify({"ok": True})

@app.route("/logs")
def logs():
    if not auth(): return "err", 403
    return jsonify({"logs": LOGS[-100:], "loc": LOC})

@app.route("/devices")
def devices():
    if not auth(): return "err", 403
    out = []
    for k,v in DEVICES.items():
        if isinstance(v, dict):
            out.append({"id": k, "nomor": v["nomor"], "online": time.time()-v["last_seen"]<15})
    return jsonify(out)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
