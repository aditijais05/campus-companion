from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import get_user_space_ids
from app.deps import get_current_user, get_db
from app.models import Subject, TimetableSlot, User
from app.schemas import SlotBulkIn, SlotCreate, SlotOut, TodayOut

router = APIRouter(prefix="/timetable", tags=["timetable"])

IST = ZoneInfo("Asia/Kolkata")


def today_ist() -> date:
    return datetime.now(IST).date()


def slot_to_out(slot: TimetableSlot, subject_name: str) -> SlotOut:
    return SlotOut(
        id=slot.id,
        subject_id=slot.subject_id,
        subject_name=subject_name,
        weekday=slot.weekday,
        start_time=slot.start_time,
        end_time=slot.end_time,
        room=slot.room,
    )


def user_slots_query(user_id: int):
    return (
        select(TimetableSlot, Subject.name)
        .join(Subject, Subject.id == TimetableSlot.subject_id)
        .where(TimetableSlot.user_id == user_id)
        .order_by(TimetableSlot.weekday, TimetableSlot.start_time)
    )


def get_allowed_subject(db: Session, user: User, subject_id: int) -> Subject:
    """The subject must belong to a space the user is in; otherwise 404."""
    subject = db.get(Subject, subject_id)
    if subject is None or subject.space_id not in get_user_space_ids(db, user):
        raise HTTPException(status_code=404, detail="Subject not found")
    return subject


@router.get("/slots", response_model=list[SlotOut])
def list_slots(
    weekday: int | None = Query(default=None, ge=0, le=6),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = user_slots_query(user.id)
    if weekday is not None:
        query = query.where(TimetableSlot.weekday == weekday)
    return [slot_to_out(slot, name) for slot, name in db.execute(query).all()]


@router.post("/slots", response_model=SlotOut, status_code=201)
def create_slot(
    data: SlotCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    subject = get_allowed_subject(db, user, data.subject_id)
    slot = TimetableSlot(user_id=user.id, **data.model_dump())
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot_to_out(slot, subject.name)


@router.post("/slots/bulk", response_model=list[SlotOut], status_code=201)
def create_slots_bulk(
    data: SlotBulkIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    names: dict[int, str] = {}
    for item in data.slots:  # check everything first: all or nothing
        if item.subject_id not in names:
            names[item.subject_id] = get_allowed_subject(db, user, item.subject_id).name
    created = [TimetableSlot(user_id=user.id, **item.model_dump()) for item in data.slots]
    db.add_all(created)
    db.commit()
    for slot in created:
        db.refresh(slot)
    return [slot_to_out(slot, names[slot.subject_id]) for slot in created]


@router.delete("/slots/{slot_id}", status_code=204)
def delete_slot(
    slot_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    slot = db.get(TimetableSlot, slot_id)
    if slot is None or slot.user_id != user.id:
        raise HTTPException(status_code=404, detail="Slot not found")
    db.delete(slot)
    db.commit()


@router.get("/today", response_model=TodayOut)
def today(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    d = today_ist()
    query = user_slots_query(user.id).where(TimetableSlot.weekday == d.weekday())
    rows = db.execute(query).all()
    return TodayOut(
        date=d.isoformat(),
        weekday=d.weekday(),
        slots=[slot_to_out(slot, name) for slot, name in rows],
    )