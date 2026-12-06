"""Bitki analizi REST endpointi için API çağrısı yapmayan testler."""

import io
import unittest
from unittest.mock import patch

from PIL import Image

from backend.ai.services.openai_service import OpenAIServiceError
from backend.ai.services.plant_analysis_service import (
    MAX_IMAGE_BYTES,
    PlantAnalysisService,
    PlantCareProfile,
)
from backend.app import create_app


def identified_profile() -> PlantCareProfile:
    return PlantCareProfile.model_validate(
        {
            "analysis_status": "identified",
            "is_plant": True,
            "plant_name": "Aloe vera",
            "scientific_name": "Aloe vera",
            "identification_confidence": "yüksek",
            "alternative_species": None,
            "description": "Etli yapraklı bir sukulenttir.",
            "watering_preference": "Toprak kurudukça ölçülü sulama.",
            "watering_level": "low",
            "soil_moisture_preference": "Sulamalar arasında kuruyan toprak.",
            "soil_moisture_level": "dry",
            "temperature_min": 15.0,
            "temperature_max": 30.0,
            "humidity_preference": "Düşük veya orta nem.",
            "humidity_level": "low",
            "light_preference": "Aydınlık ortam.",
            "light_level": "high",
            "soil_type": "İyi drene olan sukulent harcı.",
            "watering_advice": "Tabakta su bırakmayın.",
            "care_tips": ["Drenaj delikli saksı kullanın."],
            "warnings": ["Kullanıcı türü doğrulamalıdır."],
            "requires_user_confirmation": True,
        }
    )


def not_plant_profile() -> PlantCareProfile:
    data = {field: None for field in (
        "plant_name",
        "scientific_name",
        "identification_confidence",
        "alternative_species",
        "description",
        "watering_preference",
        "watering_level",
        "soil_moisture_preference",
        "soil_moisture_level",
        "temperature_min",
        "temperature_max",
        "humidity_preference",
        "humidity_level",
        "light_preference",
        "light_level",
        "soil_type",
        "watering_advice",
        "care_tips",
        "warnings",
    )}
    data.update(
        analysis_status="not_plant",
        is_plant=False,
        requires_user_confirmation=False,
    )
    return PlantCareProfile.model_validate(data)


def image_bytes(image_format: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color=(66, 107, 79)).save(
        buffer,
        format=image_format,
    )
    return buffer.getvalue()


class MockOpenAIService:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.call_count = 0

    def create_structured_response(self, *_args, **_kwargs):
        self.call_count += 1
        if self.error:
            raise self.error
        return self.result


class PlantAnalysisApiTests(unittest.TestCase):
    def create_client(self, openai_result=None, openai_error=None):
        openai_service = MockOpenAIService(openai_result, openai_error)
        analysis_service = PlantAnalysisService(openai_service)
        app = create_app(
            {"TESTING": True, "INIT_DATABASE": False},
            analysis_service=analysis_service,
        )
        return app.test_client(), openai_service

    @staticmethod
    def upload(client, content: bytes, filename: str = "plant.png"):
        return client.post(
            "/api/plants/analyze",
            data={"image": (io.BytesIO(content), filename)},
            content_type="multipart/form-data",
        )

    def test_valid_image_returns_analysis_json(self):
        client, openai_service = self.create_client(identified_profile())

        response = self.upload(client, image_bytes())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["analysis_status"], "identified")
        self.assertTrue(response.json["requires_user_confirmation"])
        self.assertEqual(openai_service.call_count, 1)

    def test_missing_image_returns_400(self):
        client, _ = self.create_client(identified_profile())

        response = client.post("/api/plants/analyze", data={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], "missing_image")

    def test_corrupt_image_is_rejected_before_openai(self):
        client, openai_service = self.create_client(identified_profile())

        response = self.upload(client, b"not-an-image", "corrupt.jpg")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], "invalid_image")
        self.assertEqual(openai_service.call_count, 0)

    def test_unsupported_real_format_returns_415(self):
        client, openai_service = self.create_client(identified_profile())

        response = self.upload(client, image_bytes("BMP"), "fake.jpg")

        self.assertEqual(response.status_code, 415)
        self.assertEqual(response.json["error"]["code"], "unsupported_image_format")
        self.assertEqual(openai_service.call_count, 0)

    def test_oversized_image_returns_413_before_openai(self):
        client, openai_service = self.create_client(identified_profile())
        boundary = b"bloomly-test-boundary"
        body = b"\r\n".join(
            (
                b"--" + boundary,
                b'Content-Disposition: form-data; name="image"; filename="large.jpg"',
                b"Content-Type: image/jpeg",
                b"",
                b"0" * (MAX_IMAGE_BYTES + 1),
                b"--" + boundary + b"--",
                b"",
            )
        )
        response = client.post(
            "/api/plants/analyze",
            data=body,
            content_type=f"multipart/form-data; boundary={boundary.decode()}",
        )

        self.assertEqual(response.status_code, 413)
        self.assertIn(
            response.json["error"]["code"],
            {"image_too_large", "request_too_large"},
        )
        self.assertEqual(openai_service.call_count, 0)

    def test_not_plant_is_a_success_without_confirmation(self):
        client, _ = self.create_client(not_plant_profile())

        response = self.upload(client, image_bytes(), "cup.png")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["analysis_status"], "not_plant")
        self.assertFalse(response.json["is_plant"])
        self.assertFalse(response.json["requires_user_confirmation"])
        self.assertIsNone(response.json["watering_level"])

    def test_openai_errors_use_expected_http_statuses(self):
        scenarios = [
            ("connection_error", 503),
            ("insufficient_quota", 429),
            ("timeout", 504),
            ("invalid_structured_response", 502),
        ]

        for error_code, expected_status in scenarios:
            with self.subTest(error_code=error_code):
                error = OpenAIServiceError("Güvenli test hatası.", code=error_code)
                client, _ = self.create_client(openai_error=error)

                response = self.upload(client, image_bytes())

                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(response.json["error"]["code"], error_code)

    def test_existing_sensor_and_history_endpoints_still_work(self):
        client, _ = self.create_client(identified_profile())

        sensor_response = client.get("/api/sensors")
        with patch("backend.app.get_measurements", return_value=[]):
            history_response = client.get("/api/history")

        self.assertEqual(sensor_response.status_code, 200)
        self.assertIn("connected", sensor_response.json)
        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(history_response.json, [])


if __name__ == "__main__":
    unittest.main()
