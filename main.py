from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import serial
import threading
import json
import time
import requests
import os

app = FastAPI(title="Sensor Reader API", version="1.0.0")

# Add CORS Middleware so React Native/browser can connect without CORS issues
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to Arduino on COM6
try:
    ser = serial.Serial("COM6", 9600, timeout=1)
    print("[SUCCESS] Arduino connected on COM6")
except Exception as e:
    print(f"[WARNING] Arduino not connected on COM6: {e}. Running in demo/fallback mode.")
    ser = None

latest_sensor = None

# ─────────────────────────────
# 1️⃣ READ SERIAL CONTINUOUSLY
# ─────────────────────────────
def read_serial_continuously():
    global latest_sensor
    if ser is None:
        print("Demo mode: No serial connection to read.")
        return
        
    print("Listening to Arduino on COM6...")

    # Create data folder automatically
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

# ─────────────────────────────
# 2️⃣ FASTAPI ENDPOINTS
# ─────────────────────────────

@app.get("/sensor")
@app.get("/api/sensor")
def get_sensor():
    global latest_sensor
    # If no real sensor data has been read yet, check if there's saved data
    if latest_sensor is None and os.path.exists("data/sensor.json"):
        try:
            with open("data/sensor.json", "r") as f:
                latest_sensor = json.load(f)
        except Exception:
            pass

    # Default mockup sensor values if no data exists at all
    sensor_data = latest_sensor
    if sensor_data is None or not isinstance(sensor_data, dict):
        sensor_data = {
            "temperature": 29.4,
            "humidity": 58.2,
            "soil_moisture_raw": 680.0,
            "soil_moisture_percent": 42.0
        }

    # Smart, rule-based irrigation prediction calculation (in mm/day)
    moisture = float(sensor_data.get("soil_moisture_percent", 42.0))
    temp = float(sensor_data.get("temperature", 29.4))
    
    # Simple rule-based calculation
    if moisture < 30.0:
        predicted_mm = 6.25
        pred_message = "Soil is dry. High irrigation required! 🚨"
    elif moisture < 50.0:
        predicted_mm = 3.85
        pred_message = "Soil is moderately dry. Medium irrigation recommended. ⚠️"
    else:
        predicted_mm = 0.0
        pred_message = "Soil moisture is optimal. No irrigation needed. ✅"

    # Format the response payload exactly as the React Native app expects
    response_data = {
        "temperature": float(sensor_data.get("temperature", 29.4)),
        "humidity": float(sensor_data.get("humidity", 58.2)),
        "soil_moisture_raw": float(sensor_data.get("soil_moisture_raw", 680.0)),
        "soil_moisture_percent": float(sensor_data.get("soil_moisture_percent", 42.0)),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "predicted_irrigation_mm_day": predicted_mm,
        "prediction_message": pred_message
    }

    return {
        "status": "ok",
        "data": response_data
    }


@app.post("/sensor")
@app.post("/api/sensor")
def post_sensor(sensor: dict):
    global latest_sensor
    latest_sensor = sensor
    
    os.makedirs("data", exist_ok=True)
    with open("data/sensor.json", "w") as f:
        json.dump(latest_sensor, f, indent=2)
        
    return {"status": "ok", "message": "Sensor data saved"}


@app.get("/predict")
@app.get("/api/predict")
def predict():
    # Maintain compatibility with predict endpoint
    res = get_sensor()
    return res["data"]


@app.get("/health")
def health():
    return {"status": "healthy", "serial_connected": ser is not None and ser.is_open}


if __name__ == "__main__":
    import uvicorn
    # Run uvicorn on port 8001 as requested
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)