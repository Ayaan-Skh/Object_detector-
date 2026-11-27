"""
core/db_manager.py
------------------
Local SQLite database layer using Python's built-in sqlite3.
Handles schema initialisation, record insertion, and exporting the schema
(with live data) to database/schema.sql via SQLite's iterdump() method.
"""

import json
import os
import sqlite3
from datetime import datetime

from core.config import DB_PATH, SCHEMA_PATH


class DatabaseManager:
    """
    Manages all interactions with the local SQLite detections database.

    The database file and its parent directory are created automatically on
    first use — no manual setup required.
    """

    def __init__(self) -> None:
        """Initialise the database (create tables if they don't exist)."""
        self.db_path: str = DB_PATH
        self.schema_path: str = SCHEMA_PATH
        self.init_db()

    # ------------------------------------------------------------------
    # Schema initialisation
    # ------------------------------------------------------------------

    def init_db(self) -> None:
        """
        Create the database directory and detections table if missing.
        Also writes/updates database/schema.sql via iterdump() so the .sql
        file always reflects the current schema.
        """
        # Ensure the database/ directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS detections (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name       TEXT    NOT NULL,
                    detected_at     TEXT    NOT NULL,
                    object_names    TEXT    NOT NULL,
                    object_counts   TEXT    NOT NULL,
                    total_objects   INTEGER NOT NULL,
                    unknown_objects INTEGER NOT NULL
                );
            """)
            conn.commit()
            self._export_schema(conn)

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------

    def save_detection(
        self,
        file_name: str,
        counts: dict[str, int],
        total_objects: int,
        unknown_objects: int,
    ) -> bool:
        """
        Insert one detection record into the database.

        Args:
            file_name      : Name of the processed image/video file.
            counts         : Dict of class-name → detection count, e.g.
                             {"Person": 10, "Car": 5, "Unknown": 2}.
            total_objects  : Total detected objects (sum of counts values).
            unknown_objects: Count of low-confidence unknown detections.

        Returns:
            True on success, False if an error occurred (also logs to stderr).
        """
        try:
            detected_at: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Format object_names as comma-separated class keys
            object_names: str = ", ".join(counts.keys())

            # Format object_counts as a JSON string
            object_counts_json: str = json.dumps(counts)

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO detections
                        (file_name, detected_at, object_names, object_counts,
                         total_objects, unknown_objects)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        file_name,
                        detected_at,
                        object_names,
                        object_counts_json,
                        total_objects,
                        unknown_objects,
                    ),
                )
                conn.commit()
                # Keep schema.sql up to date with latest data
                self._export_schema(conn)

            return True

        except sqlite3.Error as exc:
            print(f"[DatabaseManager] Error saving detection: {exc}")
            return False

    # ------------------------------------------------------------------
    # Schema export helper
    # ------------------------------------------------------------------

    def _export_schema(self, conn: sqlite3.Connection) -> None:
        """
        Dump the full database (schema + data) to database/schema.sql
        using SQLite's iterdump() so the .sql file is always valid and
        replayable.

        Args:
            conn: An open sqlite3 Connection object.
        """
        try:
            os.makedirs(os.path.dirname(self.schema_path), exist_ok=True)
            with open(self.schema_path, "w", encoding="utf-8") as f:
                for line in conn.iterdump():
                    f.write(f"{line}\n")
        except OSError as exc:
            print(f"[DatabaseManager] Warning: could not write schema.sql: {exc}")
