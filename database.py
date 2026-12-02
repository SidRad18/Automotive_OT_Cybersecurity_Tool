
import sqlite3


def create_connection():
    connection = sqlite3.connect("cybersecurity.db")
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = create_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            environment TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS risk_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id INTEGER NOT NULL,
            threat_scenario TEXT NOT NULL,
            likelihood INTEGER NOT NULL CHECK (likelihood BETWEEN 1 AND 5),
            impact INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 5),
            risk_score INTEGER NOT NULL,
            priority TEXT NOT NULL,
            treatment_action TEXT,
            status TEXT NOT NULL DEFAULT 'Open',
            treatment_status TEXT NOT NULL DEFAULT 'Pending',
            treatment_notes TEXT,
            treatment_completed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

        # Add treatment-tracking columns to existing databases
    existing_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(risk_assessments)"
        ).fetchall()
    }

    if "treatment_status" not in existing_columns:
        connection.execute("""
            ALTER TABLE risk_assessments
            ADD COLUMN treatment_status TEXT NOT NULL DEFAULT 'Pending'
        """)

    if "treatment_notes" not in existing_columns:
        connection.execute("""
            ALTER TABLE risk_assessments
            ADD COLUMN treatment_notes TEXT
        """)

    if "treatment_completed_at" not in existing_columns:
        connection.execute("""
            ALTER TABLE risk_assessments
            ADD COLUMN treatment_completed_at TIMESTAMP
        """)
    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")
