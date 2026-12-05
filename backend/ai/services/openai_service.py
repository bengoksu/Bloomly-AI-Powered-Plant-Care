"""OpenAI Responses API için yeniden kullanılabilir bağlantı servisi."""

import os
from pathlib import Path
from typing import Any, TypeVar

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    OpenAI,
    OpenAIError,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"
DEFAULT_MODEL = "gpt-6-luna"
DEFAULT_TIMEOUT_SECONDS = 30.0
StructuredModel = TypeVar("StructuredModel", bound=BaseModel)


class OpenAIServiceError(Exception):
    """Uygulamanın güvenli biçimde gösterebileceği OpenAI servis hatası."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


class OpenAIConfigurationError(OpenAIServiceError):
    """Eksik veya geçersiz yerel OpenAI yapılandırması."""


def _extract_error_code(error: Exception) -> str | None:
    """SDK hatasındaki API hata kodunu güvenli biçimde bulur."""
    error_code = getattr(error, "code", None)
    if error_code:
        return str(error_code)

    body = getattr(error, "body", None)
    if not isinstance(body, dict):
        return None

    nested_error = body.get("error")
    if isinstance(nested_error, dict) and nested_error.get("code"):
        return str(nested_error["code"])

    if body.get("code"):
        return str(body["code"])
    return None


class OpenAIService:
    """Responses API çağrılarını ve ortak hata yönetimini kapsüller."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        load_dotenv(ENV_FILE, override=False)

        resolved_api_key = api_key or os.getenv("OPENAI_API_KEY", "").strip()
        if not resolved_api_key:
            raise OpenAIConfigurationError(
                "OPENAI_API_KEY bulunamadı. Anahtarı proje kökündeki .env "
                "dosyasına ekleyin.",
                code="missing_api_key",
            )

        self.model = model or os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip()
        self.timeout_seconds = self._resolve_timeout(timeout_seconds)
        self._client = OpenAI(
            api_key=resolved_api_key,
            timeout=self.timeout_seconds,
            max_retries=2,
        )

    @staticmethod
    def is_configured() -> bool:
        """API anahtarının tanımlı olup olmadığını istemci oluşturmadan kontrol eder."""
        load_dotenv(ENV_FILE, override=False)
        return bool(os.getenv("OPENAI_API_KEY", "").strip())

    @staticmethod
    def _resolve_timeout(timeout_seconds: float | None) -> float:
        if timeout_seconds is not None:
            return timeout_seconds

        raw_timeout = os.getenv(
            "OPENAI_TIMEOUT_SECONDS",
            str(DEFAULT_TIMEOUT_SECONDS),
        )
        try:
            resolved_timeout = float(raw_timeout)
        except ValueError as error:
            raise OpenAIConfigurationError(
                "OPENAI_TIMEOUT_SECONDS sayısal bir değer olmalıdır.",
                code="invalid_timeout",
            ) from error

        if resolved_timeout <= 0:
            raise OpenAIConfigurationError(
                "OPENAI_TIMEOUT_SECONDS sıfırdan büyük olmalıdır.",
                code="invalid_timeout",
            )
        return resolved_timeout

    def _send_request(
        self,
        request: dict[str, Any],
        response_model: type[StructuredModel] | None = None,
    ) -> Any:
        """Responses API çağrısını ortak hata yönetimiyle çalıştırır."""
        try:
            if response_model is not None:
                return self._client.responses.parse(
                    **request,
                    text_format=response_model,
                )
            return self._client.responses.create(**request)
        except AuthenticationError as error:
            raise OpenAIServiceError(
                "OpenAI API anahtarı geçersiz veya iptal edilmiş.",
                code="invalid_api_key",
            ) from error
        except PermissionDeniedError as error:
            raise OpenAIServiceError(
                "API anahtarının bu model veya proje için erişim izni yok.",
                code="permission_denied",
            ) from error
        except APITimeoutError as error:
            raise OpenAIServiceError(
                "OpenAI isteği zaman aşımına uğradı. Daha sonra tekrar deneyin.",
                code="timeout",
            ) from error
        except APIConnectionError as error:
            raise OpenAIServiceError(
                "OpenAI hizmetine bağlanılamadı. İnternet bağlantısını kontrol edin.",
                code="connection_error",
            ) from error
        except RateLimitError as error:
            if _extract_error_code(error) == "insufficient_quota":
                raise OpenAIServiceError(
                    "OpenAI API bakiyesi veya kullanım kotası yetersiz.",
                    code="insufficient_quota",
                ) from error
            raise OpenAIServiceError(
                "OpenAI istek sınırına ulaşıldı. Kısa süre sonra tekrar deneyin.",
                code="rate_limit",
            ) from error
        except BadRequestError as error:
            raise OpenAIServiceError(
                "OpenAI isteği geçersiz. Model ve gönderilen girdiyi kontrol edin.",
                code="bad_request",
            ) from error
        except APIStatusError as error:
            raise OpenAIServiceError(
                f"OpenAI hizmeti beklenmeyen bir durum döndürdü ({error.status_code}).",
                code="api_error",
            ) from error
        except OpenAIError as error:
            raise OpenAIServiceError(
                "OpenAI isteği tamamlanamadı.",
                code="openai_error",
            ) from error

    @staticmethod
    def _check_response_state(response: Any) -> None:
        """Eksik veya güvenlik nedeniyle reddedilmiş yanıtları algılar."""
        if getattr(response, "status", None) == "incomplete":
            raise OpenAIServiceError(
                "OpenAI yanıtı tamamlanamadı. Görseli veya isteği tekrar deneyin.",
                code="incomplete_response",
            )

        for output_item in getattr(response, "output", []):
            for content_item in getattr(output_item, "content", []):
                if getattr(content_item, "type", None) == "refusal":
                    raise OpenAIServiceError(
                        "OpenAI bu görüntü analizini güvenlik nedeniyle yanıtlamadı.",
                        code="response_refused",
                    )

    def create_response(
        self,
        input_data: str | list[dict[str, Any]],
        *,
        instructions: str | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        """Metin veya yapılandırılmış görüntü girdisiyle metin yanıtı üretir."""
        request: dict[str, Any] = {
            "model": self.model,
            "input": input_data,
        }
        if instructions:
            request["instructions"] = instructions
        if max_output_tokens is not None:
            request["max_output_tokens"] = max_output_tokens

        response = self._send_request(request)
        self._check_response_state(response)
        output_text = response.output_text.strip()
        if not output_text:
            raise OpenAIServiceError(
                "OpenAI yanıtında metin bulunamadı.",
                code="empty_response",
            )
        return output_text

    def create_structured_response(
        self,
        input_data: str | list[dict[str, Any]],
        response_model: type[StructuredModel],
        *,
        instructions: str | None = None,
        max_output_tokens: int | None = None,
    ) -> StructuredModel:
        """Yanıtı Structured Outputs ile Pydantic modeline doğrular."""
        request: dict[str, Any] = {
            "model": self.model,
            "input": input_data,
            "store": False,
        }
        if instructions:
            request["instructions"] = instructions
        if max_output_tokens is not None:
            request["max_output_tokens"] = max_output_tokens

        try:
            response = self._send_request(request, response_model)
        except ValidationError as error:
            raise OpenAIServiceError(
                "OpenAI yanıtı beklenen JSON şemasına uymadı.",
                code="invalid_structured_response",
            ) from error
        self._check_response_state(response)
        parsed_response = response.output_parsed
        if parsed_response is None:
            raise OpenAIServiceError(
                "OpenAI yanıtı beklenen JSON şemasına uymadı.",
                code="invalid_structured_response",
            )
        return parsed_response
