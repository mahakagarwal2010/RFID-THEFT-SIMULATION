RFID Theft Detection - Online Simulation
=======================================

Folder contents:
- app.py             : Flask backend and dashboard
- templates/index.html : Dashboard HTML
- dataset.csv        : Synthetic dataset of RFID reads (tag_id, timestamp, zone, rssi, label)
- aggregated_training.csv : Aggregated per-tag training data used to train model
- model.pkl          : Pretrained IsolationForest model and feature list
- simulator.py       : Simple script to POST simulated events to the backend (requires server running)
- requirements.txt   : Python packages required

Quick start:
1. Create a virtual environment and install requirements:
   python -m venv venv
   source venv/bin/activate   # or venv\\Scripts\\activate on Windows
   pip install -r requirements.txt

2. Run the Flask app:
   python app.py
   Open http://127.0.0.1:5000 in your browser to view the dashboard.

3. Open a new terminal and run the simulator to stream events:
   python simulator.py

4. Use the "Train ML Model" button to retrain the IsolationForest on collected events from the DB.
5. Use /api/predict_tag/<TAGID> to predict anomaly for a specific tag (e.g., /api/predict_tag/TAG0001)

Notes & Next steps (ideas you can extend):
- Replace rule-based check with ML-based detection on per-tag aggregated features
- Add real-time websocket or Server-Sent Events (SSE) for push updates
- Replace SQLite with MySQL/Postgres and add authentication for dashboard
- Integrate real RC522 readers with Arduino/ESP and forward reads to /api/event
- Improve dataset realism by adding timestamps across days and more noisy reads