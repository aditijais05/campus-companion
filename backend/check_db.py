from sqlalchemy import text

from app.database import engine

print("DB host:", engine.url.host)
with engine.connect() as conn:
    print("Database OK:", conn.execute(text("select 1")).scalar())