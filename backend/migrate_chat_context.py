
from sqlalchemy import inspect, text

from app.database.connection import engine


columns = [
    column["name"]
    for column in inspect(engine).get_columns("chat_sessions")
]

if "context" not in columns:
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE chat_sessions "
                "ADD COLUMN context JSON NOT NULL DEFAULT '{}'"
            )
        )

    print("Added context column successfully.")

else:
    print("Context column already exists.")

print("Chat context column ready.")
