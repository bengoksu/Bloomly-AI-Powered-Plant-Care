"""Bitki CRUD endpointleri için geçici SQLite veritabanı kullanan testler."""

import copy
import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from backend import database
from backend.ai.services.plant_analysis_service import PlantCareProfile
from backend.app import create_app


VALID_PLANT = {
    "analysis_status": "identified",
    "is_plant": True,
    "is_confirmed": True,
    "nickname": "Sabır",
    "plant_name": "Aloe vera",
    "scientific_name": "Aloe vera",
    "description": "Etli yapraklı bir sukulent.",
    "identification_confidence": "yüksek",
    "watering_preference": "Toprak kurudukça sulama",
    "watering_level": "low",
    "soil_moisture_preference": "Kuruyan toprak",
    "soil_moisture_level": "dry",
    "temperature_min": 15,
    "temperature_max": 30,
    "humidity_preference": None,
    "humidity_level": None,
    "light_preference": "Aydınlık ortam",
    "light_level": "high",
    "soil_type": "Sukulent harcı",
    "watering_advice": "Tabakta su bırakmayın.",
    "care_tips": ["Drenaj delikli saksı kullanın."],
    "warnings": None,
}


def analysis_profile():
    data = copy.deepcopy(VALID_PLANT)
    data.pop("is_confirmed")
    data.pop("nickname")
    data.update(
        alternative_species=None,
        requires_user_confirmation=True,
    )
    return PlantCareProfile.model_validate(data)


def image_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color=(50, 100, 60)).save(buffer, format="PNG")
    return buffer.getvalue()


class FakeAnalysisService:
    def __init__(self):
        self.call_count = 0

    def analyze_image_bytes(self, _content):
        self.call_count += 1
        return analysis_profile()


class PlantsApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_directory.name) / "api-test.db"
        database.init_db()
        self.analysis_service = FakeAnalysisService()
        app = create_app(
            {"TESTING": True, "INIT_DATABASE": False},
            analysis_service=self.analysis_service,
        )
        self.client = app.test_client()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_directory.cleanup()

    def test_crud_endpoints(self):
        create_response = self.client.post("/api/plants", json=VALID_PLANT)
        self.assertEqual(create_response.status_code, 201)
        plant_id = create_response.json["id"]
        self.assertEqual(create_response.json["nickname"], "Sabır")
        self.assertEqual(self.analysis_service.call_count, 0)

        list_response = self.client.get("/api/plants")
        detail_response = self.client.get(f"/api/plants/{plant_id}")
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(len(list_response.json), 1)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.json["plant_name"], "Aloe vera")

        patch_response = self.client.patch(
            f"/api/plants/{plant_id}", json={"nickname": "Vera"}
        )
        self.assertEqual(patch_response.status_code, 200)
        self.assertEqual(patch_response.json["nickname"], "Vera")

        delete_response = self.client.delete(f"/api/plants/{plant_id}")
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(self.client.get("/api/plants").json, [])

    def test_unconfirmed_and_not_plant_payloads_return_400(self):
        scenarios = (
            {"is_confirmed": False},
            {"analysis_status": "not_plant", "is_plant": False},
            {"analysis_status": "unidentified"},
        )
        for updates in scenarios:
            payload = copy.deepcopy(VALID_PLANT)
            payload.update(updates)
            with self.subTest(updates=updates):
                response = self.client.post("/api/plants", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json["error"]["code"], "invalid_plant_data")
        self.assertEqual(self.client.get("/api/plants").json, [])

    def test_invalid_care_data_returns_400(self):
        scenarios = (
            {"watering_level": "çok"},
            {"temperature_min": 31, "temperature_max": 20},
            {"plant_name": "  "},
            {"care_tips": "liste değil"},
            {"temperature_min": "15"},
            {"nickname": "x" * 101},
        )
        for updates in scenarios:
            payload = copy.deepcopy(VALID_PLANT)
            payload.update(updates)
            with self.subTest(updates=updates):
                response = self.client.post("/api/plants", json=payload)
                self.assertEqual(response.status_code, 400)

    def test_missing_plant_endpoints_return_404(self):
        for method, path, kwargs in (
            (self.client.get, "/api/plants/999", {}),
            (self.client.patch, "/api/plants/999", {"json": {"nickname": "Yok"}}),
            (self.client.delete, "/api/plants/999", {}),
        ):
            with self.subTest(path=path, method=method.__name__):
                response = method(path, **kwargs)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json["error"]["code"], "plant_not_found")

    def test_invalid_json_and_patch_fields_return_400(self):
        response = self.client.post(
            "/api/plants", data="not-json", content_type="text/plain"
        )
        self.assertEqual(response.status_code, 400)

        plant_id = self.client.post("/api/plants", json=VALID_PLANT).json["id"]
        response = self.client.patch(
            f"/api/plants/{plant_id}",
            json={"nickname": "Yeni", "plant_name": "Değişmesin"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(database.get_plant(plant_id)["nickname"], "Sabır")

    def test_analysis_does_not_automatically_save_plant(self):
        response = self.client.post(
            "/api/plants/analyze",
            data={"image": (io.BytesIO(image_bytes()), "plant.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["analysis_status"], "identified")
        self.assertEqual(self.analysis_service.call_count, 1)
        self.assertEqual(database.get_plants(), [])


if __name__ == "__main__":
    unittest.main()
