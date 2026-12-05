"""Bitki analiz servisi için gerçek API çağrısı yapmayan otomatik testler."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image
from pydantic import ValidationError

from backend.ai.services.openai_service import OpenAIServiceError
from backend.ai.services.plant_analysis_service import (
    MAX_IMAGE_BYTES,
    PlantAnalysisError,
    PlantAnalysisService,
    PlantCareProfile,
    PlantImageValidationError,
    validate_image,
)


def valid_profile_data() -> dict:
    return {
        "analysis_status": "identified",
        "is_plant": True,
        "plant_name": "Barış çiçeği",
        "scientific_name": "Spathiphyllum wallisii",
        "identification_confidence": "orta",
        "alternative_species": ["Spathiphyllum floribundum"],
        "description": "Parlak yapraklı, tropikal bir iç mekân bitkisidir.",
        "watering_preference": "Toprağın üst kısmı hafif kuruduğunda sulanabilir.",
        "watering_level": "medium",
        "soil_moisture_preference": "Hafif nemli, fakat su içinde kalmayan toprak.",
        "soil_moisture_level": "slightly_moist",
        "temperature_min": 18.0,
        "temperature_max": 27.0,
        "humidity_preference": "Orta ile yüksek hava nemi.",
        "humidity_level": "high",
        "light_preference": "Aydınlık ve doğrudan güneş almayan ortam.",
        "light_level": "medium",
        "soil_type": "İyi drene olan, organik maddeli saksı harcı.",
        "watering_advice": "Saksı tabağında su bırakmayın.",
        "care_tips": ["Yapraklardaki tozu düzenli olarak temizleyin."],
        "warnings": ["Bakım ihtiyacı mevsime ve ortama göre değişebilir."],
        "requires_user_confirmation": True,
    }


def empty_profile_data(
    analysis_status: str,
    is_plant: bool,
    warnings: list[str] | None = None,
) -> dict:
    return {
        "analysis_status": analysis_status,
        "is_plant": is_plant,
        "plant_name": None,
        "scientific_name": None,
        "identification_confidence": None,
        "alternative_species": None,
        "description": None,
        "watering_preference": None,
        "watering_level": None,
        "soil_moisture_preference": None,
        "soil_moisture_level": None,
        "temperature_min": None,
        "temperature_max": None,
        "humidity_preference": None,
        "humidity_level": None,
        "light_preference": None,
        "light_level": None,
        "soil_type": None,
        "watering_advice": None,
        "care_tips": None,
        "warnings": warnings,
        "requires_user_confirmation": analysis_status == "unidentified",
    }


class MockOpenAIService:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.call_count = 0
        self.last_input = None

    def create_structured_response(self, input_data, response_model, **kwargs):
        self.call_count += 1
        self.last_input = input_data
        if self.error:
            raise self.error
        return self.result


class PlantAnalysisServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_png(self, name: str = "plant.png") -> Path:
        image_path = self.temp_path / name
        Image.new("RGB", (80, 80), color=(66, 107, 79)).save(image_path)
        return image_path

    def test_valid_mock_response_is_parsed_and_requires_confirmation(self) -> None:
        image_path = self.create_png()
        mock_service = MockOpenAIService(valid_profile_data())
        service = PlantAnalysisService(mock_service)

        profile = service.analyze_image(image_path)

        self.assertIsInstance(profile, PlantCareProfile)
        self.assertEqual(profile.plant_name, "Barış çiçeği")
        self.assertTrue(profile.requires_user_confirmation)
        self.assertEqual(mock_service.call_count, 1)
        instruction_text = mock_service.last_input[0]["content"][0]["text"]
        self.assertIn("ana konu", instruction_text)
        self.assertIn("kenarda kırpılmış", instruction_text)
        image_url = mock_service.last_input[0]["content"][1]["image_url"]
        self.assertTrue(image_url.startswith("data:image/png;base64,"))

    def test_cup_response_is_not_plant_and_has_no_care_profile(self) -> None:
        image_path = self.create_png()
        data = empty_profile_data("not_plant", False)
        mock_service = MockOpenAIService(data)

        profile = PlantAnalysisService(mock_service).analyze_image(image_path)

        self.assertFalse(profile.is_plant)
        self.assertEqual(profile.analysis_status, "not_plant")
        self.assertIsNone(profile.plant_name)
        self.assertIsNone(profile.watering_level)
        self.assertIsNone(profile.watering_advice)
        self.assertFalse(profile.requires_user_confirmation)

    def test_uncertain_identification_requests_a_clearer_photo(self) -> None:
        image_path = self.create_png()
        data = empty_profile_data(
            "unidentified",
            True,
            warnings=["Tür güvenle belirlenemedi."],
        )
        data["identification_confidence"] = "düşük"

        profile = PlantAnalysisService(MockOpenAIService(data)).analyze_image(
            image_path
        )

        self.assertTrue(any("Daha net" in item for item in profile.warnings or []))
        self.assertIsNone(profile.watering_preference)
        self.assertIsNone(profile.temperature_min)
        self.assertEqual(profile.identification_confidence, "düşük")

    def test_unclear_image_has_no_plant_or_care_profile(self) -> None:
        image_path = self.create_png()
        data = empty_profile_data(
            "unclear_image",
            False,
            warnings=["Görüntü bulanık."],
        )

        profile = PlantAnalysisService(MockOpenAIService(data)).analyze_image(
            image_path
        )

        self.assertEqual(profile.analysis_status, "unclear_image")
        self.assertFalse(profile.is_plant)
        self.assertIsNone(profile.plant_name)
        self.assertIsNone(profile.light_level)
        self.assertTrue(any("yeniden" in item for item in profile.warnings or []))

    def test_inconsistent_not_plant_response_is_rejected(self) -> None:
        image_path = self.create_png()
        data = empty_profile_data("not_plant", True)

        with self.assertRaises(PlantAnalysisError) as context:
            PlantAnalysisService(MockOpenAIService(data)).analyze_image(image_path)

        self.assertEqual(context.exception.code, "invalid_plant_profile")

    def test_unidentified_response_cannot_contain_care_data(self) -> None:
        data = empty_profile_data(
            "unidentified",
            True,
            warnings=["Daha net fotoğraf gerekli."],
        )
        data["watering_preference"] = "Az sulama"

        with self.assertRaises(ValidationError):
            PlantCareProfile.model_validate(data)

    def test_machine_readable_care_enums_are_validated(self) -> None:
        data = valid_profile_data()
        data["watering_level"] = "extreme"

        with self.assertRaises(ValidationError):
            PlantCareProfile.model_validate(data)

    def test_known_plant_scenarios_accept_standard_categories(self) -> None:
        scenarios = [
            ("Kaktüs", "low", "very_dry", "low", "high"),
            ("Aloe vera", "low", "dry", "low", "high"),
            ("Menekşe", "medium", "slightly_moist", "medium", "medium"),
        ]

        for name, watering, moisture, humidity, light in scenarios:
            with self.subTest(plant=name):
                data = valid_profile_data()
                data["plant_name"] = name
                data["watering_level"] = watering
                data["soil_moisture_level"] = moisture
                data["humidity_level"] = humidity
                data["light_level"] = light

                profile = PlantCareProfile.model_validate(data)

                self.assertEqual(profile.analysis_status, "identified")
                self.assertTrue(profile.is_plant)

    def test_invalid_schema_is_reported(self) -> None:
        image_path = self.create_png()
        service = PlantAnalysisService(MockOpenAIService({"is_plant": True}))

        with self.assertRaises(PlantAnalysisError) as context:
            service.analyze_image(image_path)

        self.assertEqual(context.exception.code, "invalid_plant_profile")

    def test_api_error_is_translated_without_exposing_request(self) -> None:
        image_path = self.create_png()
        api_error = OpenAIServiceError("İstek zaman aşımına uğradı.", code="timeout")
        service = PlantAnalysisService(MockOpenAIService(error=api_error))

        with self.assertRaises(PlantAnalysisError) as context:
            service.analyze_image(image_path)

        self.assertEqual(context.exception.code, "timeout")

    def test_corrupt_image_is_rejected_before_api_call(self) -> None:
        image_path = self.temp_path / "corrupt.jpg"
        image_path.write_bytes(b"not-an-image")
        mock_service = MockOpenAIService(valid_profile_data())

        with self.assertRaises(PlantImageValidationError) as context:
            PlantAnalysisService(mock_service).analyze_image(image_path)

        self.assertEqual(context.exception.code, "invalid_image")
        self.assertEqual(mock_service.call_count, 0)

    def test_unsupported_image_format_is_rejected(self) -> None:
        image_path = self.temp_path / "plant.bmp"
        Image.new("RGB", (20, 20)).save(image_path)

        with self.assertRaises(PlantImageValidationError) as context:
            validate_image(image_path)

        self.assertEqual(context.exception.code, "unsupported_image_format")

    def test_oversized_file_is_rejected_before_reading(self) -> None:
        image_path = self.temp_path / "large.jpg"
        with image_path.open("wb") as image_file:
            image_file.seek(MAX_IMAGE_BYTES)
            image_file.write(b"0")

        with self.assertRaises(PlantImageValidationError) as context:
            validate_image(image_path)

        self.assertEqual(context.exception.code, "image_too_large")

    def test_animated_gif_is_rejected(self) -> None:
        image_path = self.temp_path / "animated.gif"
        first_frame = Image.new("RGB", (20, 20), "green")
        second_frame = Image.new("RGB", (20, 20), "pink")
        first_frame.save(
            image_path,
            save_all=True,
            append_images=[second_frame],
            duration=100,
            loop=0,
        )

        with self.assertRaises(PlantImageValidationError) as context:
            validate_image(image_path)

        self.assertEqual(context.exception.code, "animated_image_not_supported")

    def test_exact_soil_moisture_percentage_is_rejected(self) -> None:
        data = valid_profile_data()
        data["soil_moisture_preference"] = "%45 ile %60 arasında"

        with self.assertRaises(ValidationError):
            PlantCareProfile.model_validate(data)

    def test_schema_forbids_unknown_fields(self) -> None:
        data = valid_profile_data()
        data["unexpected_field"] = "istenmeyen"

        with self.assertRaises(ValidationError):
            PlantCareProfile.model_validate(data)


if __name__ == "__main__":
    unittest.main()
