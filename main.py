from fastapi import FastAPI
import serial
import threading
import json
import time
import requests

app = FastAPI()

ser = serial.Serial("COM7", 9600, timeout=1)
latest_sensor = None

# ─────────────────────────────
# 1️⃣ READ SERIAL CONTINUOUSLY
# ─────────────────────────────
def read_serial_continuously():
    global latest_sensor
    print("Listening to Arduino on COM7...")

    # Create data folder automatically
    import os
    os.makedirs("data", exist_ok=True)

    while True:
        try:
            line = ser.readline().decode().strip()

            if line.startswith("{"):
                latest_sensor = json.loads(line)

                with open("data/sensor.json", "w") as f:
                    json.dump(latest_sensor, f, indent=2)

                print("Arduino:", latest_sensor)

        except Exception as e:
            print("Serial Error:", e)

        time.sleep(0.1)


threading.Thread(target=read_serial_continuously, daemon=True).start()

# ───────────────────────────────────────────────────────────────
# 2️⃣ UPLOAD LATEST SENSOR DATA EVERY 5 MINUTES TO YOUR API ENDPOINT
# ───────────────────────────────────────────────────────────────
API_URL = "https://irrigation.khray.tech/sensor"

def upload_every_5_minutes():
    while True:
        if latest_sensor:
            try:
                print("Uploading to cloud:", latest_sensor)
                response = requests.post(API_URL, json=latest_sensor, timeout=10)
                print("Cloud Response:", response.status_code, response.text)
            except Exception as e:
                print("Upload error:", e)

        time.sleep(300)  # 300 seconds = 5 minutes

threading.Thread(target=upload_every_5_minutes, daemon=True).start()


# ─────────────────────────────
# 3️⃣ FASTAPI ENDPOINTS
# ─────────────────────────────

@app.get("/sensor")
def get_sensor():
    return {"latest_sensor": latest_sensor}


@app.get("/predict")
def predict():
    if latest_sensor is None:
        return {"error": "No sensor data yet"}

    t = latest_sensor.get("temperature")
    h = latest_sensor.get("humidity")

    prediction = "Normal"
    if t > 30:
        prediction = "High Temperature Warning"

    return {"sensor": latest_sensor, "prediction": prediction}
