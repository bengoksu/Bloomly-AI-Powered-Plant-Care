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
API_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

ConfidenceLevel = Literal["düşük", "orta", "yüksek"]
AnalysisStatus = Literal[
    "identified",
    "unidentified",
    "not_plant",
    "unclear_image",
]
WateringLevel = Literal["low", "medium", "high"]
SoilMoistureLevel = Literal["very_dry", "dry", "slightly_moist", "moist"]
HumidityLevel = Literal["low", "medium", "high"]
LightLevel = Literal["low", "medium", "high"]

CARE_PROFILE_FIELDS = (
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
)

NON_PLANT_NULL_FIELDS = (
    "plant_name",
    "scientific_name",
    "identification_confidence",
    "alternative_species",
    *CARE_PROFILE_FIELDS,
)

ANALYSIS_INSTRUCTIONS = """
Sen Bloomly için yalnızca fotoğraftaki bitkiyi inceleyen temkinli bir bitki bakım
asistanısın. Bütün kullanıcı açıklamalarını Türkçe, sade ve kısa yaz.

Kurallar:
- Yalnızca fotoğrafın görünür piksellerinde gerçekten bulunan nesneleri değerlendir.
  Kadraj dışında, bir nesnenin arkasında veya fotoğrafta görünmeyen bir bitki
  bulunduğunu asla varsayma.
- Fotoğrafın ana konusunu değerlendir. Bitki, tanıma yapılabilecek kadar açık ve
  belirgin biçimde ana konu olmalıdır. Kadraj sınırında tesadüfen görünen, büyük
  ölçüde kırpılmış veya arka planda kalan küçük bir bitki parçası analiz başlatmak
  için yeterli değildir.
- Ana konuda yaprak, gövde, dal, çiçek veya görünür bitki dokusu yoksa bitki varmış
  gibi yorumlama. Bardak, telefon, masa, boş saksı, desen, baskı ve dekoratif
  nesneler bitki değildir. Örneğin ortada bir bardak varken yalnızca kenarda küçük,
  kırpılmış bir kaktüs parçası görünüyorsa ana konu bardaktır; analysis_status
  not_plant ve is_plant false olmalıdır.
- Önce analysis_status değerini belirle ve aşağıdaki durum eşleşmelerine kesin uy:
  * identified: Görünür bir bitki var ve en az Türkçe veya bilimsel adı
    belirlenebiliyor. is_plant=true; bakım alanları doldurulabilir.
  * unidentified: Görünür bir bitki var ancak türü belirlenemiyor. is_plant=true;
    bitki adları ve bütün bakım alanları null olmalıdır. Daha net fotoğraf iste.
  * not_plant: Fotoğrafta görünür bir bitki yok. is_plant=false; kimlik ve bütün
    bakım alanları null olmalıdır.
  * unclear_image: Bulanıklık, karanlık, aşırı yakın kadraj veya engellenme nedeniyle
    görünür bir bitki olup olmadığı anlaşılamıyor. Güvenli davranarak is_plant=false;
    kimlik ve bütün bakım alanlarını null yap, yeni fotoğraf iste.
- Görüntüde bitki var fakat tür güvenle belirlenemiyorsa hiçbir türe ait bakım
  bilgisi uydurma.
- identification_confidence yalnızca nitel bir güven seviyesidir; ölçülmüş doğruluk
  oranı veya yüzde değildir.
- Bakım bilgisini olası türe özgü oluştur; her bitkiye aynı koşulları uygulama.
- temperature_min ve temperature_max değerlerini yaklaşık santigrat derece olarak
  ver. Bunlar kesin bilimsel veya otomasyon eşikleri değildir.
- Kalibre edilmemiş sensör için kesin toprak nemi yüzdesi verme. Toprak nemini
  "hafif nemli", "kurumaya yakın" gibi nitel ifadelerle açıkla.
- Makine tarafından okunabilir bakım seviyelerini yalnız identified durumunda ve
  yeterli bilgi varsa uygun enum değerleriyle doldur; emin değilsen null bırak.
- Önerileri doğrudan pompa kontrolü veya otomatik sulama komutu olarak sunma.
- Bitki hastalığı teşhisi yapma ve fotoğraftan sensör değeri çıkarmaya çalışma.
- Kullanıcı türü doğrulamadan identified veya unidentified sonucu onaylanmış sayma;
  bu durumlarda requires_user_confirmation true olmalıdır. not_plant ve unclear_image
  durumlarında doğrulanacak bir tür olmadığı için requires_user_confirmation false olmalıdır.
- Bakım önerilerinin ortam, yetiştirme harcı, saksı ve mevsime göre değişebileceğini
  gerektiğinde warnings alanında belirt.
""".strip()


class PlantCareProfile(BaseModel):
    """OpenAI Structured Outputs tarafından doldurulan doğrulanmamış bakım profili."""

    model_config = ConfigDict(extra="forbid")

    analysis_status: AnalysisStatus
    is_plant: bool
    plant_name: str | None
    scientific_name: str | None
    identification_confidence: ConfidenceLevel | None
    alternative_species: list[str] | None
    description: str | None
    watering_preference: str | None
    watering_level: WateringLevel | None
    soil_moisture_preference: str | None
    soil_moisture_level: SoilMoistureLevel | None
    temperature_min: float | None
    temperature_max: float | None
    humidity_preference: str | None
    humidity_level: HumidityLevel | None
    light_preference: str | None
    light_level: LightLevel | None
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
    def validate_analysis_consistency(self) -> "PlantCareProfile":
        """Analiz durumu, bitki kararı ve bakım alanlarını tutarlı tutar."""
        if (
            self.temperature_min is not None
            and self.temperature_max is not None
            and self.temperature_min > self.temperature_max
        ):
            raise ValueError("Minimum sıcaklık maksimum sıcaklıktan büyük olamaz.")

        if self.analysis_status == "identified":
            if not self.requires_user_confirmation:
                raise ValueError("identified sonucu kullanıcı doğrulaması gerektirir.")
            if not self.is_plant:
                raise ValueError("identified durumunda is_plant true olmalıdır.")
            if self.plant_name is None and self.scientific_name is None:
                raise ValueError("identified durumunda en az bir bitki adı gereklidir.")
            if self.identification_confidence is None:
                raise ValueError("identified durumunda güven seviyesi gereklidir.")
            return self

        if self.analysis_status == "unidentified":
            if not self.requires_user_confirmation:
                raise ValueError("unidentified sonucu kullanıcı doğrulaması gerektirir.")
            if not self.is_plant:
                raise ValueError("unidentified durumunda is_plant true olmalıdır.")
            if self.plant_name is not None or self.scientific_name is not None:
                raise ValueError("unidentified durumunda bitki adları null olmalıdır.")
            if self.identification_confidence not in (None, "düşük"):
                raise ValueError("unidentified güven seviyesi yalnız düşük olabilir.")
            if any(getattr(self, field) is not None for field in CARE_PROFILE_FIELDS):
                raise ValueError("unidentified durumunda bakım profili oluşturulamaz.")
            if not self.warnings:
                raise ValueError("unidentified durumunda yeni fotoğraf istenmelidir.")
            return self

        if self.requires_user_confirmation:
            raise ValueError(
                "not_plant ve unclear_image kullanıcı tür doğrulaması gerektirmez."
            )
        if self.is_plant:
            raise ValueError(
                "not_plant ve unclear_image durumlarında is_plant false olmalıdır."
            )
        if any(getattr(self, field) is not None for field in NON_PLANT_NULL_FIELDS):
            raise ValueError(
                "Bitki doğrulanmadığında kimlik ve bakım alanları null olmalıdır."
            )
        if self.analysis_status == "unclear_image" and not self.warnings:
            raise ValueError("unclear_image durumunda yeni fotoğraf istenmelidir.")
        return self


class PlantAnalysisError(Exception):
    """Bitki analizi sırasında kullanıcıya güvenle gösterilebilecek hata."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


class PlantImageValidationError(PlantAnalysisError):
    """API çağrısından önce reddedilen görsel hatası."""


def validate_image_bytes(
    image_bytes: bytes,
    *,
    allowed_formats: set[str] | None = None,
) -> str:
    """Bellekteki görseli boyut, gerçek format ve bozulma açısından doğrular."""
    if not image_bytes:
        raise PlantImageValidationError(
            "Görsel dosyası boş.",
            code="empty_image",
        )
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise PlantImageValidationError(
            "Görsel 10 MB sınırını aşıyor. Daha küçük bir fotoğraf seçin.",
            code="image_too_large",
        )

    from io import BytesIO

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(image_bytes)) as image:
                image.verify()
            with Image.open(BytesIO(image_bytes)) as image:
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

    accepted_formats = allowed_formats or set(SUPPORTED_IMAGE_FORMATS)
    mime_type = SUPPORTED_IMAGE_FORMATS.get(image_format)
    if image_format not in accepted_formats:
        mime_type = None
    if mime_type is None:
        supported_names = ", ".join(sorted(accepted_formats))
        raise PlantImageValidationError(
            f"Yalnızca {supported_names} formatındaki görseller desteklenir.",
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

    return mime_type


def validate_image(image_path: str | Path) -> tuple[bytes, str]:
    """Dosya yolundaki görseli doğrular; komut satırı kullanımını geriye uyumlu tutar."""
    path = Path(image_path).expanduser()
    if not path.is_file():
        raise PlantImageValidationError(
            f"Görsel dosyası bulunamadı: {path}",
            code="image_not_found",
        )

    if path.stat().st_size > MAX_IMAGE_BYTES:
        raise PlantImageValidationError(
            "Görsel 10 MB sınırını aşıyor. Daha küçük bir fotoğraf seçin.",
            code="image_too_large",
        )

    image_bytes = path.read_bytes()
    mime_type = validate_image_bytes(image_bytes)
    return image_bytes, mime_type


class PlantAnalysisService:
    """Doğrulanmış görseli mevcut OpenAI servisiyle analiz eder."""

    def __init__(self, openai_service: OpenAIService) -> None:
        self.openai_service = openai_service

    def analyze_image(self, image_path: str | Path) -> PlantCareProfile:
        """Fotoğrafı analiz eder ve kullanıcı onayı bekleyen bakım profili döndürür."""
        image_bytes, mime_type = validate_image(image_path)
        return self._analyze_validated_image(image_bytes, mime_type)

    def analyze_image_bytes(self, image_bytes: bytes) -> PlantCareProfile:
        """REST yüklemesini diske kaydetmeden doğrular ve analiz eder."""
        mime_type = validate_image_bytes(
            image_bytes,
            allowed_formats=API_IMAGE_FORMATS,
        )
        return self._analyze_validated_image(image_bytes, mime_type)

    def _analyze_validated_image(
        self,
        image_bytes: bytes,
        mime_type: str,
    ) -> PlantCareProfile:
        """Önceden doğrulanmış görseli Responses API'ye gönderir."""
        encoded_image = base64.b64encode(image_bytes).decode("ascii")
        image_data_url = f"data:{mime_type};base64,{encoded_image}"

        input_data = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "Yalnızca fotoğrafta gerçekten görünen nesnelere bak. "
                            "Kadraj dışında bitki varsayma. Bitki açık ve belirgin "
                            "ana konu değilse; yalnızca kenarda kırpılmış küçük bir "
                            "parçası görünüyorsa bitki analizi yapma. Önce standart "
                            "analiz durumunu belirle; yalnız identified durumunda "
                            "doğrulanmamış bakım profilini oluştur."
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
        """Belirsiz analizlerde kullanıcıdan yeni fotoğraf istenmesini garanti eder."""
        warnings_list = list(profile.warnings or [])
        if profile.analysis_status == "unidentified":
            photo_request = (
                "Tür belirlenemedi. Daha net, yakın ve farklı açıdan bir fotoğraf çekin."
            )
            if photo_request not in warnings_list:
                warnings_list.append(photo_request)
        elif profile.analysis_status == "unclear_image":
            photo_request = (
                "Görüntü yeterince net değil. Bitkiyi aydınlıkta, bütünü görünecek "
                "şekilde yeniden fotoğraflayın."
            )
            if photo_request not in warnings_list:
                warnings_list.append(photo_request)

        return profile.model_copy(
            update={
                "warnings": warnings_list or None,
                "requires_user_confirmation": profile.analysis_status
                in {"identified", "unidentified"},
            }
        )
