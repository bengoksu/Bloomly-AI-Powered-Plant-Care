"""OpenAI Responses API bağlantısını küçük bir metin isteğiyle kontrol eder."""

from services.openai_service import (
    OpenAIConfigurationError,
    OpenAIService,
    OpenAIServiceError,
)


def main() -> int:
    """Bağlantı testini çalıştırır ve işletim sistemi çıkış kodunu döndürür."""
    try:
        service = OpenAIService()
        response = service.create_response(
            "Sadece 'Bloomly OpenAI bağlantısı başarılı.' yaz.",
            max_output_tokens=30,
        )
    except OpenAIConfigurationError as error:
        print(f"Yapılandırma eksik [{error.code}]: {error}")
        return 1
    except OpenAIServiceError as error:
        print(f"Bağlantı testi başarısız [{error.code}]: {error}")
        return 1

    print("OpenAI bağlantı testi başarılı.")
    print("Kullanılan model:", service.model)
    print("API yanıtı:", response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
