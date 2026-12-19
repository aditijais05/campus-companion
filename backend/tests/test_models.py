from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import User


def test_can_create_user():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(User(email="a@b.com", password_hash="x", name="A"))
        session.commit()
        assert session.scalar(select(User.email)) == "a@b.com"