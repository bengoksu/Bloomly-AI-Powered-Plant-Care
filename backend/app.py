import math
import threading
import time
from datetime import datetime
from io import BytesIO

import serial
from flask import Flask, Request, jsonify
from flask_cors import CORS

try:
    from .database import get_measurements, init_db, save_measurement
    from .routes.plant_analysis import (
        register_plant_analysis_routes,
        register_upload_error_handler,
    )
    from .routes.plants import register_plant_routes
except ImportError:
    from database import get_measurements, init_db, save_measurement
    from routes.plant_analysis import (
        register_plant_analysis_routes,
        register_upload_error_handler,
    )
    from routes.plants import register_plant_routes


UPDATE_INTERVAL = 300
MAX_MULTIPART_REQUEST_BYTES = 11 * 1024 * 1024

sensor_data = {
    "temperature": None,
    "humidity": None,
    "light": None,
    "water_level": None,
    "water_depth": None,
    "status": "Veri bekleniyor",
    "updated_at": None,
}

last_update = 0
last_publish = None
lock = threading.Lock()
arduino = None


class InMemoryUploadRequest(Request):
    """Sınırlandırılmış fotoğraf yüklemelerini geçici dosyaya yazmadan işler."""

    def _get_file_stream(
        self,
        total_content_length,
        content_type,
        filename=None,
        content_length=None,
    ):
        return BytesIO()


def number(value):
    try:
        result = float(value.replace("%", "").replace("cm", "").strip())
        return result if math.isfinite(result) else None
    except ValueError:
        return None


def read_arduino():
    global sensor_data, last_update, last_publish

    if arduino is None:
        return

    time.sleep(3)
    print("Arduino baglantisi kuruldu!")
    frame = {}

    while True:
        try:
            line = arduino.readline().decode("utf-8", errors="replace").strip()

            if not line:
                continue

            if line.startswith("Sicaklik:"):
                frame = {
                    "temperature": number(line.split(":", 1)[1]),
                    "humidity": None,
                    "light": None,
                    "water_level": None,
                    "water_depth": None,
                    "status": "Bilinmiyor",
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

                    if last_publish is None or now - last_publish >= UPDATE_INTERVAL:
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
                "Sensor hatasi!",
            ]:
                frame["status"] = line
        except serial.SerialException:
            print("Arduino baglantisi kesildi!")
            break


def create_app(test_config=None, analysis_service=None):
    """Flask uygulamasını ve bütün REST endpointlerini oluşturur."""
    flask_app = Flask(__name__)
    flask_app.request_class = InMemoryUploadRequest
    flask_app.config.from_mapping(
        MAX_CONTENT_LENGTH=MAX_MULTIPART_REQUEST_BYTES,
        INIT_DATABASE=True,
    )
    if test_config:
        flask_app.config.update(test_config)

    CORS(flask_app)
    if flask_app.config["INIT_DATABASE"]:
        init_db()

    @flask_app.get("/api/sensors")
    def get_sensors():
        with lock:
            data = sensor_data.copy()
            data["connected"] = (
                last_update > 0 and time.monotonic() - last_update < 7
            )
        return jsonify(data)

    @flask_app.get("/api/history")
    def history():
        return jsonify(get_measurements())

    register_plant_analysis_routes(flask_app, analysis_service)
    register_plant_routes(flask_app)
    register_upload_error_handler(flask_app)
    return flask_app


app = create_app()


if __name__ == "__main__":
    print(app.url_map)
    try:
        arduino = serial.Serial("COM8", 9600, timeout=2)
    except serial.SerialException:
        print("Arduino baglantisi kurulamadi; REST API sensor olmadan baslatiliyor.")
    else:
        thread = threading.Thread(target=read_arduino, daemon=True)
        thread.start()

    try:
        app.run(host="127.0.0.1", port=5000, debug=False)
    finally:
        if arduino is not None:
            arduino.close()
