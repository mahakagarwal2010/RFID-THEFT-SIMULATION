from flask import Flask, request, jsonify, render_template, send_from_directory
import sqlite3, os, pickle, time, random, json
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "events.db")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")

# Initialize DB
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tag_id TEXT,
        timestamp TEXT,
        zone TEXT,
        rssi INTEGER,
        predicted_anomaly INTEGER DEFAULT 0
    )""")
    conn.commit()
    conn.close()

app = Flask(__name__)
init_db()

# Load model
model_data = None
features = []
if os.path.exists(MODEL_PATH):
    model_data = pickle.load(open(MODEL_PATH, "rb"))
    model = model_data["model"]
    features = model_data["features"]
else:
    model = None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/event", methods=["POST"])
def add_event():
    data = request.get_json()
    tag_id = data.get("tag_id")
    timestamp = data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    zone = data.get("zone")
    rssi = int(data.get("rssi", -60))

    # insert to DB
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO events (tag_id,timestamp,zone,rssi) VALUES (?,?,?,?)",
              (tag_id, timestamp, zone, rssi))
    conn.commit()
    conn.close()

    # rule-based theft detection
    predicted = 0
    if zone == "exit":
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT zone FROM events WHERE tag_id=? ORDER BY id", (tag_id,))
        rows = c.fetchall()
        conn.close()
        zones = [r[0] for r in rows[:-1]]
        if "checkout" not in zones:
            predicted = 1

    # update predicted_anomaly
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE events SET predicted_anomaly=? WHERE id=(SELECT MAX(id) FROM events)",
              (predicted,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "predicted_anomaly": predicted})


@app.route("/api/events", methods=["GET"])
def list_events():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM events ORDER BY id DESC LIMIT 200", conn)
    conn.close()
    return df.to_json(orient="records")


@app.route("/api/train_ml", methods=["POST"])
def train_ml():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT tag_id, timestamp, zone, rssi FROM events", conn)
    conn.close()
    if df.empty:
        return jsonify({"status": "no_data"}), 400
    agg = df.groupby("tag_id").agg(
        mean_rssi=("rssi", "mean"),
        scans_count=("zone", "count"),
        shelf_count=("zone", lambda s: (s == "shelf").sum()),
        checkout_count=("zone", lambda s: (s == "checkout").sum()),
        exit_count=("zone", lambda s: (s == "exit").sum()),
        other_count=("zone", lambda s: (s == "other").sum())
    ).reset_index()
    X = agg[["mean_rssi", "scans_count", "shelf_count", "checkout_count",
             "exit_count", "other_count"]].fillna(0).values
    from sklearn.ensemble import IsolationForest
    iso = IsolationForest(n_estimators=100, contamination=0.15, random_state=42)
    iso.fit(X)
    pickle.dump({"model": iso,
                 "features": ["mean_rssi", "scans_count", "shelf_count",
                              "checkout_count", "exit_count", "other_count"]},
                open(MODEL_PATH, "wb"))
    return jsonify({"status": "trained", "rows": len(agg)})


@app.route("/api/predict_tag/<tag_id>", methods=["GET"])
def predict_tag(tag_id):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT tag_id, timestamp, zone, rssi FROM events WHERE tag_id=?",
                           conn, params=(tag_id,))
    conn.close()
    if df.empty:
        return jsonify({"status": "no_data"}), 404
    agg = df.groupby("tag_id").agg(
        mean_rssi=("rssi", "mean"),
        scans_count=("zone", "count"),
        shelf_count=("zone", lambda s: (s == "shelf").sum()),
        checkout_count=("zone", lambda s: (s == "checkout").sum()),
        exit_count=("zone", lambda s: (s == "exit").sum()),
        other_count=("zone", lambda s: (s == "other").sum())
    ).reset_index()
    X = agg[["mean_rssi", "scans_count", "shelf_count", "checkout_count",
             "exit_count", "other_count"]].fillna(0).values
    if os.path.exists(MODEL_PATH):
        md = pickle.load(open(MODEL_PATH, "rb"))
        iso = md["model"]
        pred = iso.predict(X)
        score = iso.decision_function(X)[0]
        is_anom = 1 if pred[0] == -1 else 0
        return jsonify({"status": "ok", "anomaly": int(is_anom), "score": float(score)})
    else:
        return jsonify({"status": "no_model"}), 404


# ---------- NEW SECTION: online scenario simulator ----------
@app.route("/api/simulate_scenario", methods=["POST"])
def simulate_scenario():
    """
    Simulate theft or normal scenarios directly from the web dashboard
    JSON: {"scenario": "theft"|"normal"|"mixed"}
    """
    payload = request.get_json() or {}
    scenario = payload.get("scenario", "theft")
    tag_id = payload.get("tag_id") or f"SIM{random.randint(1000,9999)}"
    now = datetime.now()
    events = []

    def insert_event(tid, ts, zone, rssi):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO events (tag_id,timestamp,zone,rssi) VALUES (?,?,?,?)",
                  (tid, ts.strftime("%Y-%m-%d %H:%M:%S"), zone, int(rssi)))
        conn.commit()
        last_id = c.lastrowid
        conn.close()
        events.append({"id": last_id, "tag_id": tid, "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                       "zone": zone, "rssi": int(rssi)})

    if scenario == "normal":
        seq = ["shelf", "checkout", "exit"]
    elif scenario == "theft":
        seq = ["shelf", "exit"]
    elif scenario == "mixed":
        # two parallel examples
        simulate_scenario()  # fallback to recursion not required
        seq = ["shelf", "exit"]
    else:
        seq = ["shelf", "exit"]

    ts = now
    for z in seq:
        rssi = random.gauss(-55 if z != "exit" else -70, 5)
        insert_event(tag_id, ts, z, rssi)
        ts += timedelta(seconds=1)

    # check if theft (exit without checkout)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT zone FROM events WHERE tag_id=? ORDER BY id", (tag_id,))
    zones = [r[0] for r in c.fetchall()]
    predicted = 1 if "checkout" not in zones and "exit" in zones else 0
    c.execute("UPDATE events SET predicted_anomaly=? WHERE tag_id=?", (predicted, tag_id))
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "tag_id": tag_id, "scenario": scenario, "predicted": predicted})


@app.route("/download/<path:filename>")
def download_file(filename):
    return send_from_directory(BASE_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
