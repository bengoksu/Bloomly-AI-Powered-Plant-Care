"""Fotoğraftan bitki tanıma ve doğrulanmamış bakım profili oluşturma servisi."""

import base64
import re
import warnings
from pathlib import Path
from typing import Literal

from PIL import Image, UnidentifiedImageError
from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    field_validator,
    model_validator,
)

try:
    from .openai_service import OpenAIService, OpenAIServiceError
except ImportError:
    from openai_service import OpenAIService, OpenAIServiceError


MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
SUPPORTED_IMAGE_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "GIF": "image/gif",
}

ConfidenceLevel = Literal["düşük", "orta", "yüksek"]

ANALYSIS_INSTRUCTIONS = """
Sen Bloomly için yalnızca fotoğraftaki bitkiyi inceleyen temkinli bir bitki bakım
asistanısın. Bütün kullanıcı açıklamalarını Türkçe, sade ve kısa yaz.

Kurallar:
- Yalnızca görüntüde gözlenebilen özelliklere dayan. Emin olmadığın bilgiyi uydurma.
- Fotoğrafta bitki yoksa is_plant=false yap; tanımlama ve bakım alanlarını null döndür.
- Görüntüde bitki var fakat tür güvenle belirlenemiyorsa bitki adlarını null bırak,
  güven seviyesini "düşük" yap ve warnings alanında daha net, yakın veya farklı
  açıdan fotoğraf iste.
- identification_confidence yalnızca nitel bir güven seviyesidir; ölçülmüş doğruluk
  oranı veya yüzde değildir.
- Bakım bilgisini olası türe özgü oluştur; her bitkiye aynı koşulları uygulama.
- temperature_min ve temperature_max değerlerini yaklaşık santigrat derece olarak
  ver. Bunlar kesin bilimsel veya otomasyon eşikleri değildir.
- Kalibre edilmemiş sensör için kesin toprak nemi yüzdesi verme. Toprak nemini
  "hafif nemli", "kurumaya yakın" gibi nitel ifadelerle açıkla.
- Önerileri doğrudan pompa kontrolü veya otomatik sulama komutu olarak sunma.
- Bitki hastalığı teşhisi yapma ve fotoğraftan sensör değeri çıkarmaya çalışma.
- Kullanıcı türü doğrulamadan profili onaylanmış sayma;
  requires_user_confirmation her zaman true olmalıdır.
- Bakım önerilerinin ortam, yetiştirme harcı, saksı ve mevsime göre değişebileceğini
  gerektiğinde warnings alanında belirt.
""".strip()


class PlantCareProfile(BaseModel):
    """OpenAI Structured Outputs tarafından doldurulan doğrulanmamış bakım profili."""

    model_config = ConfigDict(extra="forbid")

    is_plant: bool
    plant_name: str | None
    scientific_name: str | None
    identification_confidence: ConfidenceLevel | None
    alternative_species: list[str] | None
    description: str | None
    watering_preference: str | None
    soil_moisture_preference: str | None
    temperature_min: float | None
    temperature_max: float | None
    humidity_preference: str | None
    light_preference: str | None
    soil_type: str | None
    watering_advice: str | None
    care_tips: list[str] | None
    warnings: list[str] | None
    requires_user_confirmation: bool

    @field_validator("soil_moisture_preference")
    @classmethod
    def reject_exact_soil_moisture_percentage(cls, value: str | None) -> str | None:
        """Kalibre edilmemiş sensör için kesin yüzde üretilmesini engeller."""
        if value and ("%" in value or re.search(r"\byüzde\b", value, re.IGNORECASE)):
            raise ValueError("Toprak nemi tercihi kesin bir yüzde içeremez.")
        return value

    @model_validator(mode="after")
    def validate_temperature_range(self) -> "PlantCareProfile":
        if (
            self.temperature_min is not None
            and self.temperature_max is not None
            and self.temperature_min > self.temperature_max
        ):
            raise ValueError("Minimum sıcaklık maksimum sıcaklıktan büyük olamaz.")
        return self


class PlantAnalysisError(Exception):
    """Bitki analizi sırasında kullanıcıya güvenle gösterilebilecek hata."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


class PlantImageValidationError(PlantAnalysisError):
    """API çağrısından önce reddedilen görsel hatası."""


def validate_image(image_path: str | Path) -> tuple[bytes, str]:
    """Görseli boyut, format, animasyon ve bozulma açısından doğrular."""
    path = Path(image_path).expanduser()
    if not path.is_file():
        raise PlantImageValidationError(
            f"Görsel dosyası bulunamadı: {path}",
            code="image_not_found",
        )

    file_size = path.stat().st_size
    if file_size == 0:
        raise PlantImageValidationError(
            "Görsel dosyası boş.",
            code="empty_image",
        )
    if file_size > MAX_IMAGE_BYTES:
        raise PlantImageValidationError(
            "Görsel 10 MB sınırını aşıyor. Daha küçük bir fotoğraf seçin.",
            code="image_too_large",
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                image_format = (image.format or "").upper()
                width, height = image.size
                is_animated = bool(getattr(image, "is_animated", False))
    except (UnidentifiedImageError, OSError, SyntaxError) as error:
        raise PlantImageValidationError(
            "Görsel bozuk veya desteklenen bir resim dosyası değil.",
            code="invalid_image",
        ) from error
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise PlantImageValidationError(
            "Görsel güvenli piksel sınırını aşıyor.",
            code="image_too_many_pixels",
        ) from error

    mime_type = SUPPORTED_IMAGE_FORMATS.get(image_format)
    if mime_type is None:
        raise PlantImageValidationError(
            "Yalnızca JPEG, PNG, WEBP ve animasyonsuz GIF görseller desteklenir.",
            code="unsupported_image_format",
        )
    if is_animated:
        raise PlantImageValidationError(
            "Animasyonlu GIF desteklenmiyor. Tek karelik bir görsel kullanın.",
            code="animated_image_not_supported",
        )
    if width * height > MAX_IMAGE_PIXELS:
        raise PlantImageValidationError(
            "Görsel 25 megapiksel sınırını aşıyor. Fotoğrafı küçültün.",
            code="image_too_many_pixels",
        )

    return path.read_bytes(), mime_type


class PlantAnalysisService:
    """Doğrulanmış görseli mevcut OpenAI servisiyle analiz eder."""

    def __init__(self, openai_service: OpenAIService) -> None:
        self.openai_service = openai_service

    def analyze_image(self, image_path: str | Path) -> PlantCareProfile:
        """Fotoğrafı analiz eder ve kullanıcı onayı bekleyen bakım profili döndürür."""
        image_bytes, mime_type = validate_image(image_path)
        encoded_image = base64.b64encode(image_bytes).decode("ascii")
        image_data_url = f"data:{mime_type};base64,{encoded_image}"

        input_data = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "Bu fotoğrafta bir bitki olup olmadığını belirle. "
                            "Mümkünse türünü tanı ve doğrulanmamış bakım profilini "
                            "verilen şemaya göre oluştur."
                        ),
                    },
                    {
                        "type": "input_image",
                        "image_url": image_data_url,
                        "detail": "auto",
                    },
                ],
            }
        ]

        try:
            result = self.openai_service.create_structured_response(
                input_data,
                PlantCareProfile,
                instructions=ANALYSIS_INSTRUCTIONS,
                max_output_tokens=1600,
            )
            profile = PlantCareProfile.model_validate(result)
        except ValidationError as error:
            raise PlantAnalysisError(
                "OpenAI yanıtı bakım profili şemasına uymadı.",
                code="invalid_plant_profile",
            ) from error
        except OpenAIServiceError as error:
            raise PlantAnalysisError(str(error), code=error.code) from error

        return self._apply_safety_rules(profile)

    @staticmethod
    def _apply_safety_rules(profile: PlantCareProfile) -> PlantCareProfile:
        """Model yanıtını kullanıcı doğrulaması ve bitki olmayan görseller için sınırlar."""
        if not profile.is_plant:
            return PlantCareProfile(
                is_plant=False,
                plant_name=None,
                scientific_name=None,
                identification_confidence=None,
                alternative_species=None,
                description=None,
                watering_preference=None,
                soil_moisture_preference=None,
                temperature_min=None,
                temperature_max=None,
                humidity_preference=None,
                light_preference=None,
                soil_type=None,
                watering_advice=None,
                care_tips=None,
                warnings=None,
                requires_user_confirmation=True,
            )

        warnings_list = list(profile.warnings or [])
        if profile.plant_name is None and profile.scientific_name is None:
            photo_request = (
                "Tür belirlenemedi. Daha net, yakın ve farklı açıdan bir fotoğraf çekin."
            )
            if photo_request not in warnings_list:
                warnings_list.append(photo_request)
            return profile.model_copy(
                update={
                    "identification_confidence": "düşük",
                    "description": None,
                    "watering_preference": None,
                    "soil_moisture_preference": None,
                    "temperature_min": None,
                    "temperature_max": None,
                    "humidity_preference": None,
                    "light_preference": None,
                    "soil_type": None,
                    "watering_advice": None,
                    "care_tips": None,
                    "warnings": warnings_list,
                    "requires_user_confirmation": True,
                }
            )

        return profile.model_copy(
            update={
                "warnings": warnings_list or None,
                "requires_user_confirmation": True,
            }
        )
