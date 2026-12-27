
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.types import Integer

from app.database.connection import Base

# Import all models so SQLAlchemy knows every table.
from app.models import user, restaurant, dish, cart, order, chat


def main():
    backend_dir = Path(__file__).resolve().parent
    sqlite_path = backend_dir / "twiggy.db"

    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {sqlite_path}")

    # Read the PostgreSQL URL without changing your main .env.
    config = dotenv_values(backend_dir / "migration.env")
    database_url = config.get("DATABASE_URL")

    if not database_url:
        raise ValueError("DATABASE_URL missing in migration.env")

    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg2://",
            1
        )

    source_engine = create_engine(
        URL.create("sqlite", database=str(sqlite_path))
    )

    target_engine = create_engine(
        database_url,
        pool_pre_ping=True
    )

    tables = Base.metadata.sorted_tables

    try:
        # Check that destination tables do not contain existing data.
        inspector = inspect(target_engine)
        existing_tables = set(inspector.get_table_names())

        for table in tables:
            if table.name in existing_tables:
                with target_engine.connect() as connection:
                    count = connection.execute(
                        text(f'SELECT COUNT(*) FROM "{table.name}"')
                    ).scalar_one()

                if count > 0:
                    raise RuntimeError(
                        f"Destination table {table.name} "
                        f"already contains {count} records. "
                        "Migration stopped to prevent duplicates."
                    )

        # Create the destination schema.
        Base.metadata.create_all(bind=target_engine)

        print("\nStarting SQLite to PostgreSQL migration...\n")

        with source_engine.connect() as source, \
             target_engine.begin() as target:

            for table in tables:
                result = source.execute(table.select())
                total = 0

                while True:
                    rows = result.mappings().fetchmany(500)

                    if not rows:
                        break

                    target.execute(
                        table.insert(),
                        [dict(row) for row in rows]
                    )

                    total += len(rows)

                print(f"{table.name}: {total} records copied")

        # Reset PostgreSQL sequences after preserving integer IDs.
        with target_engine.begin() as connection:
            preparer = target_engine.dialect.identifier_preparer

            for table in tables:
                if len(table.primary_key.columns) != 1:
                    continue

                column = list(table.primary_key.columns)[0]

                if not isinstance(column.type, Integer):
                    continue

                sequence = connection.execute(
                    text("""
                        SELECT pg_get_serial_sequence(
                            :table_name, :column_name
                        )
                    """),
                    {
                        "table_name": table.name,
                        "column_name": column.name
                    }
                ).scalar_one_or_none()

                if sequence:
                    table_name = preparer.quote(table.name)
                    column_name = preparer.quote(column.name)

                    connection.execute(
                        text(f"""
                            SELECT setval(
                                CAST(:sequence_name AS regclass),
                                COALESCE(MAX({column_name}), 1),
                                MAX({column_name}) IS NOT NULL
                            )
                            FROM {table_name}
                        """),
                        {"sequence_name": sequence}
                    )

        print("\n===== MIGRATION VERIFICATION =====")

        with target_engine.connect() as connection:
            for table in tables:
                count = connection.execute(
                    text(f'SELECT COUNT(*) FROM "{table.name}"')
                ).scalar_one()

                print(f"{table.name}: {count} records")

        print("\nMigration completed successfully!")

    finally:
        source_engine.dispose()
        target_engine.dispose()


if __name__ == "__main__":
    main()
