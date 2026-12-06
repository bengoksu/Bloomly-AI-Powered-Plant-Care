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
                        # Bitki listeleme testi
            saved_plants = database.get_plants()

            assert len(saved_plants) == 1

            plant = saved_plants[0]

            assert plant["id"] == plant_id
            assert plant["nickname"] == "Minnoş"
            assert plant["plant_name"] == "Altın fıçı kaktüsü"
            assert plant["watering_level"] == "low"
            assert plant["soil_moisture_level"] == "dry"
            assert plant["is_confirmed"] is True
            assert plant["care_tips"] == test_data["care_tips"]
            assert plant["warnings"] == test_data["warnings"]

            print("\nBitki listeleme testi başarılı!")

            print("\nKayitli bitki:")
            print(plant)
                        # Bitki detay testi
            plant_detail = database.get_plant(plant_id)

            assert plant_detail is not None
            assert plant_detail["id"] == plant_id
            assert plant_detail["nickname"] == "Minnoş"
            assert plant_detail["watering_level"] == "low"
            assert plant_detail == saved_plants[0]

            print("\nBitki detay testi başarılı!")

            # Olmayan bitki testi
            missing_plant = database.get_plant(99999)

            assert missing_plant is None

            print("\nOlmayan bitki testi başarılı!")
                        # Bitki guncelleme testi
            updated = database.update_plant(
                plant_id, "Boncuk"
            )

            assert updated is True

            updated_plant = database.get_plant(plant_id)

            assert updated_plant["nickname"] == "Boncuk"
            assert updated_plant["plant_name"] == test_data["plant_name"]
            assert updated_plant["watering_level"] == "low"

            print("\nBitki güncelleme testi başarılı!")

            # Olmayan bitkiyi guncelleme testi
            result = database.update_plant(99999, "Deneme")

            assert result is False

            print("\nOlmayan bitki güncelleme testi başarılı!")
                        # Bitki silme testi
            deleted = database.delete_plant(plant_id)

            assert deleted is True
            assert database.get_plant(plant_id) is None

            print("\nBitki silme testi başarılı!")

            # Cascade kontrolu
            profile = conn.execute("""
                SELECT *
                FROM plant_care_profiles
                WHERE plant_id = ?
            """, (plant_id,)).fetchone()

            assert profile is None

            print("\nON DELETE CASCADE testi başarılı!")

            # Olmayan bitkiyi silme testi
            result = database.delete_plant(99999)

            assert result is False

            print("\nOlmayan bitki silme testi başarılı!")

            # Bitki listesinin bos oldugunu kontrol et
            assert database.get_plants() == []

            print("\nBoş bitki listesi testi başarılı!")
            print("\nTEST BAŞARILI!")

        finally:
            conn.close()

    finally:
        database.DB_PATH = original_db_path