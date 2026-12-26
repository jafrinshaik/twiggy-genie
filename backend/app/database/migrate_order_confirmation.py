from sqlalchemy import inspect, text

from app.database.connection import engine


def migrate():
    inspector = inspect(engine)

    columns = [
        column["name"]
        for column in inspector.get_columns("orders")
    ]

    if "confirmation_expires_at" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE orders "
                    "ADD COLUMN confirmation_expires_at DATETIME"
                )
            )

        print("Added confirmation_expires_at column.")
    else:
        print("Column already exists. No migration needed.")


if __name__ == "__main__":
    migrate()