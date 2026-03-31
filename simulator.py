
# Simple simulator to post events to the running Flask backend.
# Usage: python simulator.py
import requests, time, random, csv, sys
SERVER = "http://127.0.0.1:5000"
# read dataset to get tag ids and generate realistic events
import pandas as pd
df = pd.read_csv("dataset.csv")
tags = df["tag_id"].unique().tolist()

zones = ["shelf","other","checkout","exit"]
def push_event(tag_id, zone):
    payload = {"tag_id": tag_id, "zone": zone, "rssi": int(random.gauss(-55 if zone!='exit' else -70,5))}
    try:
        r = requests.post(SERVER+"/api/event", json=payload, timeout=2)
        print("pushed", payload, r.json())
    except Exception as e:
        print("error sending", e)

if __name__ == "__main__":
    print("Starting simulator. Press Ctrl+C to stop.")
    while True:
        tag = random.choice(tags)
        # 70% chance normal movement choose shelf->checkout->exit sequence; 30% choose theft sequence shelf->exit
        if random.random() < 0.7:
            seq = ["shelf","checkout","exit"]
        else:
            seq = ["shelf","exit"]
        for z in seq:
            push_event(tag,z)
            time.sleep(random.uniform(0.5,1.5))
        time.sleep(random.uniform(1,3))
