import sqlite3
import tempfile
from pathlib import Path
import database


test_data = {
    "analysis_status": "identified",
    "is_plant": True,
    "is_confirmed": True,
    "nickname": "Minnoş",
    "plant_name": "Altın fıçı kaktüsü",
    "scientific_name": "Echinocactus grusonii",
    "identification_confidence": "orta",
    "watering_preference": "Seyrek sulama",
    "watering_level": "low",
    "soil_moisture_level": "dry",
    "temperature_min": 10.0,
    "temperature_max": 35.0,
    "humidity_level": "low",
    "light_level": "high",
    "care_tips": [
        "Drenaj delikli saksı kullanın.",
        "Toprak kuruyana kadar sulamayın."
    ],
    "warnings": [
        "Dikenlerine dikkat edin."
    ]
}


original_db_path = database.DB_PATH

with tempfile.TemporaryDirectory() as temp_dir:

    try:
        database.DB_PATH = Path(temp_dir) / "test.db"

        database.init_db()

        plant_id = database.save_plant(test_data)

        print("Bitki başarıyla kaydedildi!")
        print("Bitki ID:", plant_id)

        conn = sqlite3.connect(database.DB_PATH)

        try:
            plants = conn.execute(
                "SELECT id, nickname, plant_name FROM plants"
            ).fetchall()

            profiles = conn.execute("""
                SELECT plant_id, watering_level, soil_moisture_level
                FROM plant_care_profiles
            """).fetchall()

            print("\nBitkiler:", plants)
            print("\nBakım profilleri:", profiles)

            assert plants == [
                (plant_id, "Minnoş", "Altın fıçı kaktüsü")
            ]

            assert profiles == [
                (plant_id, "low", "dry")
            ]

            print("\nTEST BAŞARILI!")

        finally:
            conn.close()

    finally:
        database.DB_PATH = original_db_path