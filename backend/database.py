import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).parent / "bloomly.db"


# Veritabanini ve tablolari olustur
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    # Sensor olcumleri tablosu
    conn.execute("""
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

    # Bitkiler tablosu
    conn.execute("""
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
    # Bitki bakim profilleri tablosu
    conn.execute("""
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

            FOREIGN KEY (plant_id)
                REFERENCES plants(id)
                ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()


# Sensor verilerini kaydet
def save_measurement(data):
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        INSERT OR IGNORE INTO measurements (
            temperature,
            humidity,
            light,
            water_level,
            water_depth,
            status,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        data["temperature"],
        data["humidity"],
        data["light"],
        data["water_level"],
        data["water_depth"],
        data["status"],
        data["updated_at"]
    ))

    conn.commit()
    conn.close()


# Gecmis sensor verilerini getir
def get_measurements():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT * FROM measurements
        ORDER BY updated_at ASC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]

def save_plant(data):

    # Bitkinin kullanici tarafindan dogrulanmasi
    if data.get("is_confirmed") is not True:
        raise ValueError("Bitki henuz dogrulanmadi.")

    if data.get("analysis_status") != "identified":
        raise ValueError("Bitki turu belirlenemedi.")

    if data.get("is_plant") is not True or not data.get("plant_name"):
        raise ValueError("Gecerli bitki bilgisi bulunamadi.")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        # Bitki bilgilerini kaydet
        cursor = conn.execute("""
            INSERT INTO plants (
                nickname,
                plant_name,
                scientific_name,
                description,
                identification_confidence,
                is_confirmed
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data.get("nickname"),
            data["plant_name"],
            data.get("scientific_name"),
            data.get("description"),
            data.get("identification_confidence"),
            1
        ))

        # Eklenen bitkinin ID degerini al
        plant_id = cursor.lastrowid

        # Bakim profilini kaydet
        conn.execute("""
            INSERT INTO plant_care_profiles (
                plant_id,
                watering_preference,
                watering_level,
                soil_moisture_preference,
                soil_moisture_level,
                temperature_min,
                temperature_max,
                humidity_preference,
                humidity_level,
                light_preference,
                light_level,
                soil_type,
                watering_advice,
                care_tips,
                warnings
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            plant_id,
            data.get("watering_preference"),
            data.get("watering_level"),
            data.get("soil_moisture_preference"),
            data.get("soil_moisture_level"),
            data.get("temperature_min"),
            data.get("temperature_max"),
            data.get("humidity_preference"),
            data.get("humidity_level"),
            data.get("light_preference"),
            data.get("light_level"),
            data.get("soil_type"),
            data.get("watering_advice"),
            json.dumps(data.get("care_tips"), ensure_ascii=False),
            json.dumps(data.get("warnings"), ensure_ascii=False)
        ))

        conn.commit()

        return plant_id

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
# Kayitli bitkileri ve bakim profillerini getir
def get_plants():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute("""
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
            INNER JOIN plant_care_profiles AS c
                ON p.id = c.plant_id
            ORDER BY p.id DESC
        """).fetchall()

        plants = []

        for row in rows:
            plant = dict(row)

            plant["care_tips"] = json.loads(
                plant["care_tips"] or "null"
            )

            plant["warnings"] = json.loads(
                plant["warnings"] or "null"
            )

            plant["is_confirmed"] = bool(
                plant["is_confirmed"]
            )

            plants.append(plant)

        return plants

    finally:
        conn.close() 
# ID degerine gore bitki detaylarini getir
def get_plant(plant_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        row = conn.execute("""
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
            INNER JOIN plant_care_profiles AS c
                ON p.id = c.plant_id
            WHERE p.id = ?
        """, (plant_id,)).fetchone()

        if row is None:
            return None

        plant = dict(row)

        plant["care_tips"] = json.loads(
            plant["care_tips"] or "null"
        )

        plant["warnings"] = json.loads(
            plant["warnings"] or "null"
        )

        plant["is_confirmed"] = bool(
            plant["is_confirmed"]
        )

        return plant

    finally:
        conn.close()   
# Bitkinin takma adini guncelle
def update_plant(plant_id, nickname):

    if not isinstance(nickname, str):
        raise ValueError("Bitki adi metin olmalidir.")

    nickname = nickname.strip()

    if not nickname:
        raise ValueError("Bitki adi bos olamaz.")

    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.execute("""
            UPDATE plants
            SET nickname = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (nickname, plant_id))

        conn.commit()

        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()  
# Bitkiyi ve iliskili bakim profilini sil
def delete_plant(plant_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        cursor = conn.execute("""
            DELETE FROM plants
            WHERE id = ?
        """, (plant_id,))

        conn.commit()

        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()                          
if __name__ == "__main__":
    init_db()
    print("Bloomly veritabani olusturuldu!")