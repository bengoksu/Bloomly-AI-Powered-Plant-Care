import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "bloomly.db"


# Veritabanini ve tabloyu olustur
def init_db():
    conn = sqlite3.connect(DB_PATH)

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

def get_measurements():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT * FROM measurements
        ORDER BY updated_at ASC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]
if __name__ == "__main__":
    init_db()
    print("Bloomly veritabani olusturuldu!")