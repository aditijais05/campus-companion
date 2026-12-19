import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import get_user_space_ids, require_membership
from app.deps import get_current_user, get_db
from app.models import Space, SpaceMember, Subject, User
from app.schemas import (
    JoinIn,
    MemberOut,
    SpaceCreate,
    SpaceOut,
    SubjectCreate,
    SubjectOut,
)

router = APIRouter(prefix="/spaces", tags=["spaces"])
subjects_router = APIRouter(tags=["subjects"])

# No 0/O/1/I, so codes are easy to read out loud.
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_invite_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(8))


def to_space_out(space: Space, role: str) -> SpaceOut:
    return SpaceOut(
        id=space.id, name=space.name, invite_code=space.invite_code, role=role
    )


@router.post("", response_model=SpaceOut, status_code=201)
def create_space(
    data: SpaceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    for _ in range(5):  # retry on the (very unlikely) code collision
        space = Space(
            name=data.name.strip(), invite_code=new_invite_code(), owner_id=user.id
        )
        db.add(space)
        try:
            db.flush()
            break
        except IntegrityError:
            db.rollback()
    else:
        raise HTTPException(status_code=500, detail="Could not create invite code")
    db.add(SpaceMember(space_id=space.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(space)
    return to_space_out(space, "owner")


@router.get("", response_model=list[SpaceOut])
def list_spaces(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    rows = db.execute(
        select(Space, SpaceMember.role)
        .join(SpaceMember, SpaceMember.space_id == Space.id)
        .where(SpaceMember.user_id == user.id)
        .order_by(Space.id)
    ).all()
    return [to_space_out(space, role) for space, role in rows]


@router.post("/join", response_model=SpaceOut)
def join_space(
    data: JoinIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    code = data.invite_code.strip().upper()
    space = db.scalar(select(Space).where(Space.invite_code == code))
    if space is None:
        raise HTTPException(status_code=404, detail="Invalid invite code")
    membership = db.get(SpaceMember, (space.id, user.id))
    if membership is None:  # joining twice is harmless
        membership = SpaceMember(space_id=space.id, user_id=user.id, role="member")
        db.add(membership)
        db.commit()
    return to_space_out(space, membership.role)


@router.get("/{space_id}/members", response_model=list[MemberOut])
def list_members(
    space_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_membership(db, user, space_id)
    rows = db.execute(
        select(User.id, User.name, SpaceMember.role)
        .join(SpaceMember, SpaceMember.user_id == User.id)
        .where(SpaceMember.space_id == space_id)
        .order_by(User.name)
    ).all()
    return [MemberOut(user_id=r[0], name=r[1], role=r[2]) for r in rows]


@router.get("/{space_id}/subjects", response_model=list[SubjectOut])
def list_subjects(
    space_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_membership(db, user, space_id)
    return db.scalars(
        select(Subject).where(Subject.space_id == space_id).order_by(Subject.name)
    ).all()


@router.post("/{space_id}/subjects", response_model=SubjectOut, status_code=201)
def create_subject(
    space_id: int,
    data: SubjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_membership(db, user, space_id)
    subject = Subject(
        space_id=space_id,
        name=data.name.strip(),
        code=data.code,
        required_percent=data.required_percent,
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@subjects_router.get("/subjects", response_model=list[SubjectOut])
def all_my_subjects(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    """Subjects from every space the user belongs to."""
    space_ids = get_user_space_ids(db, user)
    if not space_ids:
        return []
    return db.scalars(
        select(Subject).where(Subject.space_id.in_(space_ids)).order_by(Subject.name)
    ).all()