"""SQLite katmanı için gerçek bloomly.db dosyasını kullanmayan testler."""

import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path

from backend import database


PLANT_DATA = {
    "analysis_status": "identified",
    "is_plant": True,
    "is_confirmed": True,
    "nickname": "Minnoş",
    "plant_name": "Altın fıçı kaktüsü",
    "scientific_name": "Echinocactus grusonii",
    "description": "Küre biçimli bir kaktüs.",
    "identification_confidence": "orta",
    "watering_preference": "Seyrek sulama",
    "watering_level": "low",
    "soil_moisture_preference": "Sulamalar arasında kuruyan toprak",
    "soil_moisture_level": "dry",
    "temperature_min": 10.0,
    "temperature_max": 35.0,
    "humidity_preference": "Düşük nem",
    "humidity_level": "low",
    "light_preference": "Aydınlık ortam",
    "light_level": "high",
    "soil_type": "İyi drene olan kaktüs harcı",
    "watering_advice": "Toprak kurumadan sulamayın.",
    "care_tips": [
        "Drenaj delikli saksı kullanın.",
        "Toprak kuruyana kadar sulamayın.",
    ],
    "warnings": ["Dikenlerine dikkat edin."],
}


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_directory.name) / "test.db"
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_directory.cleanup()

    def plant_data(self, **updates):
        data = copy.deepcopy(PLANT_DATA)
        data.update(updates)
        return data

    def test_successful_crud(self):
        plant_id = database.save_plant(self.plant_data())
        plants = database.get_plants()
        self.assertEqual(len(plants), 1)
        self.assertEqual(plants[0]["id"], plant_id)
        self.assertIs(plants[0]["is_confirmed"], True)
        self.assertEqual(plants[0]["care_tips"], PLANT_DATA["care_tips"])

        self.assertTrue(database.update_plant(plant_id, "Boncuk"))
        self.assertEqual(database.get_plant(plant_id)["nickname"], "Boncuk")
        self.assertTrue(database.delete_plant(plant_id))
        self.assertIsNone(database.get_plant(plant_id))

    def test_unconfirmed_plant_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "doğrulanmadı"):
            database.save_plant(self.plant_data(is_confirmed=False))

    def test_non_plant_and_non_identified_results_are_rejected(self):
        scenarios = (
            {"is_plant": False},
            {"analysis_status": "not_plant", "is_plant": False},
            {"analysis_status": "unidentified"},
        )
        for updates in scenarios:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                database.save_plant(self.plant_data(**updates))

    def test_invalid_care_categories_are_rejected(self):
        for field in database.CARE_LEVELS:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                database.save_plant(self.plant_data(**{field: "invalid"}))

    def test_invalid_temperature_range_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Minimum sıcaklık"):
            database.save_plant(
                self.plant_data(temperature_min=40, temperature_max=10)
            )

    def test_empty_plant_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Bitki adı boş"):
            database.save_plant(self.plant_data(plant_name="   "))

    def test_invalid_data_types_and_non_finite_numbers_are_rejected(self):
        scenarios = (
            {"plant_name": 123},
            {"nickname": ["Minnoş"]},
            {"temperature_min": "10"},
            {"temperature_max": float("inf")},
            {"temperature_min": float("nan")},
            {"care_tips": "Bir liste değil"},
            {"warnings": ["Geçerli", 3]},
            {"watering_level": 1},
        )
        for updates in scenarios:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                database.save_plant(self.plant_data(**updates))

    def test_missing_plant_operations(self):
        self.assertIsNone(database.get_plant(99999))
        self.assertFalse(database.update_plant(99999, "Deneme"))
        self.assertFalse(database.delete_plant(99999))

    def test_care_profile_failure_rolls_back_plant(self):
        connection = database.get_db_connection()
        connection.execute("""
            CREATE TRIGGER fail_care_profile
            BEFORE INSERT ON plant_care_profiles
            BEGIN
                SELECT RAISE(ABORT, 'bakım profili test hatası');
            END
        """)
        connection.commit()
        connection.close()

        with self.assertRaises(sqlite3.IntegrityError):
            database.save_plant(self.plant_data())

        connection = database.get_db_connection()
        plant_count = connection.execute("SELECT COUNT(*) FROM plants").fetchone()[0]
        connection.close()
        self.assertEqual(plant_count, 0)

    def test_delete_cascades_to_care_profile(self):
        plant_id = database.save_plant(self.plant_data())
        self.assertTrue(database.delete_plant(plant_id))

        connection = database.get_db_connection()
        profile = connection.execute(
            "SELECT id FROM plant_care_profiles WHERE plant_id = ?", (plant_id,)
        ).fetchone()
        connection.close()
        self.assertIsNone(profile)

    def test_multiple_plants_keep_their_own_care_profiles(self):
        cactus_id = database.save_plant(self.plant_data())
        fern_id = database.save_plant(
            self.plant_data(
                nickname="Eğrelti",
                plant_name="Boston eğreltisi",
                scientific_name="Nephrolepis exaltata",
                watering_level="high",
                soil_moisture_level="moist",
                humidity_level="high",
                light_level="medium",
            )
        )

        self.assertEqual(database.get_plant(cactus_id)["watering_level"], "low")
        self.assertEqual(database.get_plant(fern_id)["watering_level"], "high")
        self.assertEqual(len(database.get_plants()), 2)

    def test_records_survive_reopened_connections(self):
        plant_id = database.save_plant(self.plant_data())
        first_connection = database.get_db_connection()
        self.assertEqual(first_connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        first_connection.close()

        reopened_connection = database.get_db_connection()
        row = reopened_connection.execute(
            "SELECT plant_name FROM plants WHERE id = ?", (plant_id,)
        ).fetchone()
        reopened_connection.close()
        self.assertEqual(row["plant_name"], PLANT_DATA["plant_name"])

    def test_measurement_storage_is_unchanged(self):
        measurement = {
            "temperature": 24.5,
            "humidity": 55.0,
            "light": 700.0,
            "water_level": 80.0,
            "water_depth": 12.0,
            "status": "Her sey yolunda!",
            "updated_at": "2026-12-06T12:00:00+03:00",
        }
        database.save_measurement(measurement)
        database.save_measurement(measurement)
        self.assertEqual(database.get_measurements(), [{"id": 1, **measurement}])


if __name__ == "__main__":
    unittest.main()
