import json
import math
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).parent / "bloomly.db"
MAX_NICKNAME_LENGTH = 100

CARE_LEVELS = {
    "watering_level": {"low", "medium", "high"},
    "soil_moisture_level": {"very_dry", "dry", "slightly_moist", "moist"},
    "humidity_level": {"low", "medium", "high"},
    "light_level": {"low", "medium", "high"},
}

OPTIONAL_TEXT_FIELDS = (
    "scientific_name",
    "description",
    "identification_confidence",
    "watering_preference",
    "soil_moisture_preference",
    "humidity_preference",
    "light_preference",
    "soil_type",
    "watering_advice",
)

PLANT_SELECT = """
    SELECT
        p.*,
        c.watering_preference,
        c.watering_level,
        c.soil_moisture_preference,
        c.soil_moisture_level,
        c.temperature_min,
        c.temperature_max,
        c.humidity_preference,
        c.humidity_level,
        c.light_preference,
        c.light_level,
        c.soil_type,
        c.watering_advice,
        c.care_tips,
        c.warnings
    FROM plants AS p
    INNER JOIN plant_care_profiles AS c ON p.id = c.plant_id
"""


def get_db_connection():
    """Bloomly bağlantısını ortak ayarlarla oluşturur."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _validate_optional_text(data, field):
    value = data.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} metin veya null olmalıdır.")
    return value.strip() or None


def _validate_optional_number(data, field):
    value = data.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} sayısal bir değer veya null olmalıdır.")
    if not math.isfinite(value):
        raise ValueError(f"{field} sonlu bir sayı olmalıdır.")
    return float(value)


def _validate_text_list(data, field):
    value = data.get(field)
    if value is None:
        return None
    if not isinstance(value, list):
        raise ValueError(f"{field} metinlerden oluşan bir liste veya null olmalıdır.")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{field} yalnızca boş olmayan metinler içermelidir.")
    return [item.strip() for item in value]


def _validate_plant_data(data):
    if not isinstance(data, dict):
        raise ValueError("Bitki verisi bir JSON nesnesi olmalıdır.")
    if data.get("is_confirmed") is not True:
        raise ValueError("Bitki henüz kullanıcı tarafından doğrulanmadı.")
    if data.get("analysis_status") != "identified":
        raise ValueError("Yalnızca identified durumundaki analizler kaydedilebilir.")
    if data.get("is_plant") is not True:
        raise ValueError("Analiz sonucu geçerli bir bitki değil.")

    plant_name = data.get("plant_name")
    if not isinstance(plant_name, str):
        raise ValueError("Bitki adı metin olmalıdır.")
    plant_name = plant_name.strip()
    if not plant_name:
        raise ValueError("Bitki adı boş olamaz.")

    nickname = data.get("nickname")
    if nickname is not None:
        if not isinstance(nickname, str):
            raise ValueError("Takma ad metin veya null olmalıdır.")
        nickname = nickname.strip()
        if not nickname:
            raise ValueError("Takma ad boş olamaz.")
        if len(nickname) > MAX_NICKNAME_LENGTH:
            raise ValueError(
                f"Takma ad en fazla {MAX_NICKNAME_LENGTH} karakter olabilir."
            )

    validated = dict(data)
    validated["plant_name"] = plant_name
    validated["nickname"] = nickname
    for field in OPTIONAL_TEXT_FIELDS:
        validated[field] = _validate_optional_text(data, field)

    for field, accepted_values in CARE_LEVELS.items():
        value = data.get(field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} metin veya null olmalıdır.")
        if value not in accepted_values and value is not None:
            options = ", ".join(sorted(accepted_values))
            raise ValueError(f"{field} şu değerlerden biri olmalıdır: {options}.")
        validated[field] = value

    temperature_min = _validate_optional_number(data, "temperature_min")
    temperature_max = _validate_optional_number(data, "temperature_max")
    if (
        temperature_min is not None
        and temperature_max is not None
        and temperature_min > temperature_max
    ):
        raise ValueError("Minimum sıcaklık maksimum sıcaklıktan büyük olamaz.")
    validated["temperature_min"] = temperature_min
    validated["temperature_max"] = temperature_max
    validated["care_tips"] = _validate_text_list(data, "care_tips")
    validated["warnings"] = _validate_text_list(data, "warnings")
    return validated


def _validate_nickname(nickname):
    if not isinstance(nickname, str):
        raise ValueError("Takma ad metin olmalıdır.")
    nickname = nickname.strip()
    if not nickname:
        raise ValueError("Takma ad boş olamaz.")
    if len(nickname) > MAX_NICKNAME_LENGTH:
        raise ValueError(f"Takma ad en fazla {MAX_NICKNAME_LENGTH} karakter olabilir.")
    return nickname


def _plant_from_row(row):
    if row is None:
        return None
    plant = dict(row)
    for field in ("care_tips", "warnings"):
        plant[field] = json.loads(plant[field]) if plant[field] is not None else None
    plant["is_confirmed"] = bool(plant["is_confirmed"])
    return plant


def init_db():
    connection = get_db_connection()
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature REAL,
                humidity REAL,
                light REAL,
                water_level REAL,
                water_depth REAL,
                status TEXT,
                updated_at TEXT NOT NULL UNIQUE
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS plants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nickname TEXT,
                plant_name TEXT NOT NULL,
                scientific_name TEXT,
                description TEXT,
                identification_confidence TEXT,
                is_confirmed INTEGER NOT NULL DEFAULT 0
                    CHECK (is_confirmed IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS plant_care_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plant_id INTEGER NOT NULL UNIQUE,
                watering_preference TEXT,
                watering_level TEXT,
                soil_moisture_preference TEXT,
                soil_moisture_level TEXT,
                temperature_min REAL,
                temperature_max REAL,
                humidity_preference TEXT,
                humidity_level TEXT,
                light_preference TEXT,
                light_level TEXT,
                soil_type TEXT,
                watering_advice TEXT,
                care_tips TEXT,
                warnings TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (plant_id) REFERENCES plants(id) ON DELETE CASCADE
            )
        """)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def save_measurement(data):
    connection = get_db_connection()
    try:
        connection.execute("""
            INSERT OR IGNORE INTO measurements (
                temperature, humidity, light, water_level, water_depth, status,
                updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data["temperature"], data["humidity"], data["light"],
            data["water_level"], data["water_depth"], data["status"],
            data["updated_at"],
        ))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_measurements():
    connection = get_db_connection()
    try:
        rows = connection.execute(
            "SELECT * FROM measurements ORDER BY updated_at ASC"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def save_plant(data):
    data = _validate_plant_data(data)
    connection = get_db_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO plants (
                nickname, plant_name, scientific_name, description,
                identification_confidence, is_confirmed
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["nickname"], data["plant_name"], data["scientific_name"],
            data["description"], data["identification_confidence"], 1,
        ))
        plant_id = cursor.lastrowid
        connection.execute("""
            INSERT INTO plant_care_profiles (
                plant_id, watering_preference, watering_level,
                soil_moisture_preference, soil_moisture_level,
                temperature_min, temperature_max, humidity_preference,
                humidity_level, light_preference, light_level, soil_type,
                watering_advice, care_tips, warnings
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            plant_id, data["watering_preference"], data["watering_level"],
            data["soil_moisture_preference"], data["soil_moisture_level"],
            data["temperature_min"], data["temperature_max"],
            data["humidity_preference"], data["humidity_level"],
            data["light_preference"], data["light_level"], data["soil_type"],
            data["watering_advice"],
            json.dumps(data["care_tips"], ensure_ascii=False),
            json.dumps(data["warnings"], ensure_ascii=False),
        ))
        connection.commit()
        return plant_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_plants():
    connection = get_db_connection()
    try:
        rows = connection.execute(f"{PLANT_SELECT} ORDER BY p.id DESC").fetchall()
        return [_plant_from_row(row) for row in rows]
    finally:
        connection.close()


def get_plant(plant_id):
    connection = get_db_connection()
    try:
        row = connection.execute(
            f"{PLANT_SELECT} WHERE p.id = ?", (plant_id,)
        ).fetchone()
        return _plant_from_row(row)
    finally:
        connection.close()


def update_plant(plant_id, nickname):
    nickname = _validate_nickname(nickname)
    connection = get_db_connection()
    try:
        cursor = connection.execute("""
            UPDATE plants
            SET nickname = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (nickname, plant_id))
        connection.commit()
        return cursor.rowcount > 0
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def delete_plant(plant_id):
    connection = get_db_connection()
    try:
        cursor = connection.execute("DELETE FROM plants WHERE id = ?", (plant_id,))
        connection.commit()
        return cursor.rowcount > 0
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    print("Bloomly veritabanı oluşturuldu!")
