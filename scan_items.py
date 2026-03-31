import requests
from datetime import datetime

API_URL = "http://127.0.0.1:5000/api/event"

def send_scan(tag_id, zone):
    payload = {
        "tag_id": tag_id,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "zone": zone,
        "rssi": -55
    }
    res = requests.post(API_URL, json=payload)
    print(res.json())

# --- Test cases ---
# Normal flow:
send_scan("ITEM123", "shelf")
send_scan("ITEM123", "checkout")
send_scan("ITEM123", "exit")  # No alert — billed

# Theft:
send_scan("ITEM999", "shelf")
send_scan("ITEM999", "exit")  # 🚨 Theft alert
