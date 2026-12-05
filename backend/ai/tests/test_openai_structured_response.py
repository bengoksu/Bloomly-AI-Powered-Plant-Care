"""OpenAI Structured Outputs katmanı için ağ kullanmayan testler."""

import unittest
from types import SimpleNamespace

from backend.ai.services.openai_service import OpenAIService, OpenAIServiceError
from backend.ai.services.plant_analysis_service import PlantCareProfile
from backend.ai.tests.test_plant_analysis_service import valid_profile_data


class FakeResponses:
    def __init__(self, response) -> None:
        self.response = response

    def parse(self, **kwargs):
        return self.response


def service_with_response(response) -> OpenAIService:
    service = OpenAIService(api_key="test-only-not-real", model="gpt-6-luna")
    service._client = SimpleNamespace(responses=FakeResponses(response))
    return service


class OpenAIStructuredResponseTests(unittest.TestCase):
    def test_parsed_response_is_returned(self) -> None:
        profile = PlantCareProfile.model_validate(valid_profile_data())
        response = SimpleNamespace(
            status="completed",
            output=[],
            output_parsed=profile,
        )
        service = service_with_response(response)

        result = service.create_structured_response(
            "mock input",
            PlantCareProfile,
        )

        self.assertEqual(result, profile)

    def test_missing_parsed_output_is_rejected(self) -> None:
        response = SimpleNamespace(
            status="completed",
            output=[],
            output_parsed=None,
        )
        service = service_with_response(response)

        with self.assertRaises(OpenAIServiceError) as context:
            service.create_structured_response("mock input", PlantCareProfile)

        self.assertEqual(context.exception.code, "invalid_structured_response")

    def test_incomplete_response_is_rejected(self) -> None:
        response = SimpleNamespace(
            status="incomplete",
            output=[],
            output_parsed=None,
        )
        service = service_with_response(response)

        with self.assertRaises(OpenAIServiceError) as context:
            service.create_structured_response("mock input", PlantCareProfile)

        self.assertEqual(context.exception.code, "incomplete_response")

    def test_refusal_response_is_rejected(self) -> None:
        refusal = SimpleNamespace(type="refusal")
        output_message = SimpleNamespace(content=[refusal])
        response = SimpleNamespace(
            status="completed",
            output=[output_message],
            output_parsed=None,
        )
        service = service_with_response(response)

        with self.assertRaises(OpenAIServiceError) as context:
            service.create_structured_response("mock input", PlantCareProfile)

        self.assertEqual(context.exception.code, "response_refused")


if __name__ == "__main__":
    unittest.main()
