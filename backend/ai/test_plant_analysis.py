"""Gerçek bir fotoğrafla bitki analiz servisini elle çalıştırır."""

import argparse

from services.openai_service import OpenAIConfigurationError, OpenAIService
from services.plant_analysis_service import PlantAnalysisError, PlantAnalysisService


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bir bitki fotoğrafını OpenAI ile analiz eder.",
    )
    parser.add_argument("image_path", help="Analiz edilecek fotoğrafın dosya yolu")
    parser.add_argument(
        "--expected-status",
        choices=["identified", "unidentified", "not_plant", "unclear_image"],
        help="Gerçek API sonucunda beklenen analiz durumunu doğrular.",
    )
    arguments = parser.parse_args()

    try:
        openai_service = OpenAIService()
        analysis_service = PlantAnalysisService(openai_service)
        profile = analysis_service.analyze_image(arguments.image_path)
    except OpenAIConfigurationError as error:
        print(f"Yapılandırma eksik [{error.code}]: {error}")
        return 1
    except PlantAnalysisError as error:
        print(f"Bitki analizi başarısız [{error.code}]: {error}")
        return 1

    print(profile.model_dump_json(indent=2))
    if (
        arguments.expected_status
        and profile.analysis_status != arguments.expected_status
    ):
        print(
            "Beklenen durum eşleşmedi: "
            f"beklenen={arguments.expected_status}, "
            f"gerçek={profile.analysis_status}"
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
