import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "business_cards.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS business_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                company TEXT,
                title TEXT,
                email TEXT,
                phone TEXT,
                address TEXT,
                website TEXT,
                notes TEXT,
                raw_text TEXT,
                image_path TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def insert_card(data: dict) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO business_cards
                (name, company, title, email, phone, address, website, notes, raw_text, image_path, created_at)
            VALUES
                (:name, :company, :title, :email, :phone, :address, :website, :notes, :raw_text, :image_path, :created_at)
            """,
            {
                "name": data.get("name", ""),
                "company": data.get("company", ""),
                "title": data.get("title", ""),
                "email": data.get("email", ""),
                "phone": data.get("phone", ""),
                "address": data.get("address", ""),
                "website": data.get("website", ""),
                "notes": data.get("notes", ""),
                "raw_text": data.get("raw_text", ""),
                "image_path": data.get("image_path", ""),
                "created_at": datetime.now().isoformat(),
            },
        )
        conn.commit()
        return cursor.lastrowid


def get_all_cards(search: str = "") -> list[dict]:
    with get_connection() as conn:
        if search:
            q = f"%{search}%"
            rows = conn.execute(
                """
                SELECT * FROM business_cards
                WHERE name LIKE ? OR company LIKE ? OR email LIKE ? OR phone LIKE ?
                ORDER BY created_at DESC
                """,
                (q, q, q, q),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM business_cards ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]


def get_card(card_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM business_cards WHERE id = ?", (card_id,)
        ).fetchone()
        return dict(row) if row else None


def update_card(card_id: int, data: dict) -> bool:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE business_cards SET
                name=:name, company=:company, title=:title,
                email=:email, phone=:phone, address=:address,
                website=:website, notes=:notes
            WHERE id=:id
            """,
            {
                "id": card_id,
                "name": data.get("name", ""),
                "company": data.get("company", ""),
                "title": data.get("title", ""),
                "email": data.get("email", ""),
                "phone": data.get("phone", ""),
                "address": data.get("address", ""),
                "website": data.get("website", ""),
                "notes": data.get("notes", ""),
            },
        )
        conn.commit()
        return True


def delete_card(card_id: int) -> bool:
    with get_connection() as conn:
        conn.execute("DELETE FROM business_cards WHERE id = ?", (card_id,))
        conn.commit()
        return True
