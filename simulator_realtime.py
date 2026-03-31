import requests, time, random
from datetime import datetime

API_URL = "http://127.0.0.1:5000/api/event"

# Define simulation parameters
ZONES = ["shelf", "checkout", "exit"]
TAGS = [f"TAG{i:04d}" for i in range(1, 11)]  # 10 simulated items

def simulate_tag_movement(tag_id):
    """Simulate one RFID tag’s movement through zones."""
    # Decide if this tag will commit theft (20% chance)
    theft = random.random() < 0.2
    path = ["shelf"]
    if not theft:
        path.append("checkout")
    path.append("exit")

    for zone in path:
        # Generate realistic RSSI signal strength
        rssi = int(random.gauss(-55 if zone != "exit" else -70, 5))
        payload = {
            "tag_id": tag_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "zone": zone,
            "rssi": rssi
        }

        try:
            res = requests.post(API_URL, json=payload, timeout=3)
            if res.status_code == 200:
                data = res.json()
                status = "THEFT ⚠️" if data.get("predicted_anomaly") == 1 else "NORMAL ✅"
                print(f"{tag_id} → {zone} | RSSI={rssi} | {status}")
            else:
                print(f"{tag_id} → {zone} | Error: {res.status_code}")
        except Exception as e:
            print(f"Error sending for {tag_id}: {e}")

        # Wait a bit between zones
        time.sleep(random.uniform(0.8, 1.5))

def run_simulation():
    print("Starting realistic multi-tag simulation...")
    while True:
        # Randomly pick a few tags to move this round
        active_tags = random.sample(TAGS, random.randint(3, 7))
        for tag in active_tags:
            simulate_tag_movement(tag)
        # short pause before next cycle
        time.sleep(random.uniform(2, 4))

if __name__ == "__main__":
    run_simulation()
