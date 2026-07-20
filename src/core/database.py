import sqlite3
from datetime import date
from pathlib import Path

from src.core.transaction_repo import TransactionRepository
from src.core.fishing_repo import FishingRepository
from src.core.trucking_repo import TruckingRepository
from src.core.settings_repo import SettingsRepository


class Database(
    TransactionRepository,
    FishingRepository,
    TruckingRepository,
    SettingsRepository,
):
    def __init__(self):
        project_root = Path(__file__).resolve().parents[2]
        data_folder = project_root / "data"
        data_folder.mkdir(exist_ok=True)

        self.database_path = data_folder / "milton_manager.db"

        self.create_tables()

    def connect(self):
        return sqlite3.connect(self.database_path)

    @staticmethod
    def get_today_date():
        return date.today().isoformat()

    def create_tables(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    transaction_type TEXT NOT NULL,
                    amount REAL NOT NULL,
                    description TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'manual'
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS fish_catches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fish_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    total REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS trucking_routes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    route_name TEXT NOT NULL,
                    distance INTEGER NOT NULL,
                    income REAL NOT NULL,
                    fuel_cost REAL NOT NULL,
                    profit REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS player_balances (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    cash REAL,
                    bank REAL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            # Миграция старых локальных баз: добавляем источник операции
            # без удаления пользовательских данных.
            columns = {
                row[1] for row in cursor.execute("PRAGMA table_info(transactions)").fetchall()
            }
            if "source" not in columns:
                cursor.execute(
                    "ALTER TABLE transactions ADD COLUMN source TEXT NOT NULL DEFAULT 'manual'"
                )

            connection.commit()

    def save_player_balance(self, cash=None, bank=None):
        with self.connect() as connection:
            current = connection.execute(
                "SELECT cash, bank FROM player_balances WHERE id = 1"
            ).fetchone()
            old_cash, old_bank = current if current else (None, None)
            new_cash = old_cash if cash is None else float(cash)
            new_bank = old_bank if bank is None else float(bank)
            connection.execute(
                """
                INSERT INTO player_balances (id, cash, bank, updated_at)
                VALUES (1, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    cash = excluded.cash, bank = excluded.bank,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (new_cash, new_bank),
            )
            connection.commit()

    def get_player_balance(self):
        with self.connect() as connection:
            row = connection.execute(
                "SELECT cash, bank, updated_at FROM player_balances WHERE id = 1"
            ).fetchone()
        if not row:
            return {"cash": None, "bank": None, "total": None, "updated_at": None}
        cash, bank, updated_at = row
        values = [value for value in (cash, bank) if value is not None]
        return {
            "cash": cash, "bank": bank,
            "total": sum(values) if values else None,
            "updated_at": updated_at,
        }
