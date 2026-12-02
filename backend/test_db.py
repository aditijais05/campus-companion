
from sqlalchemy import text
from app.database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("Neon database connected successfully!")
        print("Test result:", result.scalar())

except Exception as error:
    print("Database connection failed:")
    print(error)
