from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SpaceMember, User


def get_user_space_ids(db: Session, user: User) -> list[int]:
    """IDs of every space the user belongs to. Use this to filter all queries."""
    return list(
        db.scalars(select(SpaceMember.space_id).where(SpaceMember.user_id == user.id))
    )


def require_membership(db: Session, user: User, space_id: int) -> SpaceMember:
    """Return the membership, or raise 404 if the user is not in this space."""
    membership = db.get(SpaceMember, (space_id, user.id))
    if membership is None:
        raise HTTPException(status_code=404, detail="Space not found")
    return membership