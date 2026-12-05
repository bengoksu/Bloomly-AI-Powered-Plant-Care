"""Fotoğraftan bitki analizi REST endpointi."""

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

try:
    from ..ai.services.openai_service import OpenAIConfigurationError, OpenAIService
    from ..ai.services.plant_analysis_service import (
        MAX_IMAGE_BYTES,
        PlantAnalysisError,
        PlantAnalysisService,
        PlantImageValidationError,
    )
except ImportError:
    from ai.services.openai_service import OpenAIConfigurationError, OpenAIService
    from ai.services.plant_analysis_service import (
        MAX_IMAGE_BYTES,
        PlantAnalysisError,
        PlantAnalysisService,
        PlantImageValidationError,
    )


plant_analysis_bp = Blueprint("plant_analysis", __name__)

ERROR_STATUS_CODES = {
    "empty_image": 400,
    "invalid_image": 400,
    "image_not_found": 400,
    "unsupported_image_format": 415,
    "animated_image_not_supported": 415,
    "image_too_large": 413,
    "image_too_many_pixels": 413,
    "missing_api_key": 503,
    "invalid_timeout": 503,
    "invalid_api_key": 502,
    "permission_denied": 502,
    "connection_error": 503,
    "insufficient_quota": 429,
    "rate_limit": 429,
    "timeout": 504,
    "invalid_structured_response": 502,
    "invalid_plant_profile": 502,
    "incomplete_response": 502,
    "response_refused": 502,
    "bad_request": 502,
    "api_error": 502,
    "openai_error": 502,
}


def _error_response(message: str, code: str, status_code: int):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def _get_analysis_service() -> PlantAnalysisService:
    """Uygulama başına tek analiz servisini tembel olarak oluşturur."""
    service = current_app.extensions.get("plant_analysis_service")
    if service is None:
        service = PlantAnalysisService(OpenAIService())
        current_app.extensions["plant_analysis_service"] = service
    return service


@plant_analysis_bp.post("/api/plants/analyze")
def analyze_plant():
    """multipart/form-data içindeki image alanını analiz eder."""
    uploaded_image = request.files.get("image")
    if uploaded_image is None or not uploaded_image.filename:
        return _error_response(
            "Lütfen image alanında bir fotoğraf gönderin.",
            "missing_image",
            400,
        )

    image_bytes = uploaded_image.stream.read(MAX_IMAGE_BYTES + 1)
    if len(image_bytes) > MAX_IMAGE_BYTES:
        return _error_response(
            "Görsel 10 MB sınırını aşıyor. Daha küçük bir fotoğraf seçin.",
            "image_too_large",
            413,
        )

    try:
        profile = _get_analysis_service().analyze_image_bytes(image_bytes)
    except OpenAIConfigurationError as error:
        status_code = ERROR_STATUS_CODES.get(error.code, 503)
        return _error_response(str(error), error.code, status_code)
    except PlantImageValidationError as error:
        status_code = ERROR_STATUS_CODES.get(error.code, 400)
        return _error_response(str(error), error.code, status_code)
    except PlantAnalysisError as error:
        status_code = ERROR_STATUS_CODES.get(error.code, 502)
        return _error_response(str(error), error.code, status_code)

    return jsonify(profile.model_dump(mode="json")), 200


def register_plant_analysis_routes(
    app,
    analysis_service: PlantAnalysisService | None = None,
) -> None:
    """Blueprint'i kaydeder ve testlerde servis enjeksiyonuna izin verir."""
    if analysis_service is not None:
        app.extensions["plant_analysis_service"] = analysis_service
    app.register_blueprint(plant_analysis_bp)


def register_upload_error_handler(app) -> None:
    @app.errorhandler(RequestEntityTooLarge)
    def handle_request_too_large(_error):
        return _error_response(
            "Yüklenen istek izin verilen boyut sınırını aşıyor.",
            "request_too_large",
            413,
        )
