
from flask import Flask, jsonify
from flask_cors import CORS
import serial
import threading
import time
import math
from datetime import datetime
from database import init_db, save_measurement, get_measurements

app = Flask(__name__)
CORS(app)
init_db()
arduino = serial.Serial("COM8", 9600, timeout=2)

UPDATE_INTERVAL = 300

sensor_data = {
    "temperature": None,
    "humidity": None,
    "light": None,
    "water_level": None,
    "water_depth": None,
    "status": "Veri bekleniyor",
    "updated_at": None
}

last_update = 0
last_publish = None
lock = threading.Lock()


def number(value):
    try:
        result = float(
            value.replace("%", "")
            .replace("cm", "")
            .strip()
        )
        return result if math.isfinite(result) else None

    except ValueError:
        return None


def read_arduino():
    global sensor_data, last_update, last_publish

    time.sleep(3)

    print("Arduino baglantisi kuruldu!")

    frame = {}

    while True:
        try:
            line = arduino.readline().decode(
                "utf-8", errors="replace"
            ).strip()

            if not line:
                continue

            if line.startswith("Sicaklik:"):
                frame = {
                    "temperature": number(line.split(":", 1)[1]),
                    "humidity": None,
                    "light": None,
                    "water_level": None,
                    "water_depth": None,
                    "status": "Bilinmiyor"
                }

            elif not frame:
                continue

            elif line.startswith("Hava nemi:"):
                frame["humidity"] = number(line.split(":", 1)[1])

            elif line.startswith("Isik:"):
                frame["light"] = number(line.split(":", 1)[1])

            elif line.startswith("Su seviyesi:"):
                frame["water_level"] = number(line.split(":", 1)[1])

            elif line.startswith("Tahmini su derinligi:"):
                frame["water_depth"] = number(line.split(":", 1)[1])

            elif line.startswith("Su kalibrasyonu gerekli"):
                frame["water_level"] = None
                frame["water_depth"] = None

            elif line.startswith("----------------"):
                with lock:
                    now = time.monotonic()
                    last_update = now

                    if (
                        last_publish is None
                        or now - last_publish >= UPDATE_INTERVAL
                    ):
                        sensor_data = frame.copy()

                        sensor_data["updated_at"] = (
                            datetime.now().astimezone().isoformat()
                        )

                        save_measurement(sensor_data)
                        last_publish = now

                        print("\nYeni sensor verileri:")
                        print(sensor_data)
                        print("Veritabanina kaydedildi!")
                frame = {}

            elif line in [
                "Her sey yolunda!",
                "Cok sicak!",
                "Cok soguk!",
                "Hava cok kuru!",
                "Isigim az!",
                "Sensor hatasi!"
            ]:
                frame["status"] = line

        except serial.SerialException:
            print("Arduino baglantisi kesildi!")
            break


@app.route("/api/sensors", methods=["GET"])
def get_sensors():

    with lock:
        data = sensor_data.copy()

        data["connected"] = (
            last_update > 0
            and time.monotonic() - last_update < 7
        )

    return jsonify(data)
@app.route("/api/history", methods=["GET"])
def history():
    return jsonify(get_measurements())

if __name__ == "__main__":
    print(app.url_map)
    thread = threading.Thread(
        target=read_arduino,
        daemon=True
    )

    thread.start()

    try:
        app.run(
            host="127.0.0.1",
            port=5000,
            debug=False
        )

    finally:
        arduino.close()
