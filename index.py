from flask import Flask, request, jsonify, send_file
import time, os, difflib

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(BASE_DIR, "storage")

if not os.path.exists(STORE):
    os.mkdir(STORE)

DATA_FILE  = os.path.join(STORE, "data.txt")
LOG_FILE   = os.path.join(STORE, "log.txt")
COLOR_FILE = os.path.join(STORE, "colors.txt")

COLORS = [
    "turquoise", "green", "red", "blue", "purple", "white",
    "orange", "brown", "navy", "yellow", "beige", "gray"
]

for f in [DATA_FILE, LOG_FILE, COLOR_FILE]:
    if not os.path.exists(f):
        open(f, "w", encoding="utf-8").close()


def getUserIp():
    return request.headers.get("X-Forwarded-For", request.remote_addr)


def getcolor(ip):
    with open(COLOR_FILE, "r+", encoding="utf-8") as f:
        lines = f.readlines()

        for line in lines:
            if line.startswith(ip + "|"):
                return line.strip().split("|")[1]

        used = [l.strip().split("|")[1] for l in lines if "|" in l]

        for c in COLORS:
            if c not in used:
                f.write(f"{ip}|{c}\n")
                return c

        c = COLORS[len(lines) % len(COLORS)]
        f.write(f"{ip}|{c}\n")
        return c


def can_send(ip):
    now = time.time()
    allowed = True

    with open(LOG_FILE, "r+", encoding="utf-8") as f:
        lines = f.readlines()
        f.seek(0)
        f.truncate()

        for line in lines:
            lip, t = line.strip().split("|")
            t = float(t)
            if now - t < 3:
                f.write(line)
                if lip == ip:
                    allowed = False

        if allowed:
            f.write(f"{ip}|{now}\n")

    return allowed


def too_similar(msg):
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            last = f.readlines()[-1].split("|", 1)[1].lower()
        return difflib.SequenceMatcher(None, msg.lower(), last).ratio() >= 0.8
    except:
        return False


@app.route("/")
def index():
    return send_file("index.html")


@app.route("/send", methods=["POST"])
def send():
    ip = getUserIp()
    msg = request.json.get("msg", "").strip()

    if not msg or len(msg) > 300:
        return jsonify(status="Invalid message")

    if not can_send(ip):
        return jsonify(status="Too fast.")

    if too_similar(msg):
        return jsonify(status="Very similar message.")

    color = getcolor(ip)
    safe = msg.replace("<", "").replace(">", "")

    with open(DATA_FILE, "a", encoding="utf-8") as f:
        f.write(f"{color}|{safe}\n")

    return jsonify(status="ok")


@app.route("/messages")
def messages():
    data = []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if "|" in line:
                c, m = line.strip().split("|", 1)
                data.append({"color": c, "msg": m})
    return jsonify(data)


@app.route("/data.txt")
@app.route("/log.txt")
@app.route("/colors.txt")
def blocked():
    return "404", 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
