from datetime import time
from pydantic import BaseModel, EmailStr, Field, model_validator


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str

    model_config = {"from_attributes": True}

class SpaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class JoinIn(BaseModel):
    invite_code: str = Field(min_length=4, max_length=16)


class SpaceOut(BaseModel):
    id: int
    name: str
    invite_code: str
    role: str


class MemberOut(BaseModel):
    user_id: int
    name: str
    role: str


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=30)
    required_percent: int = Field(default=75, ge=1, le=100)


class SubjectOut(BaseModel):
    id: int
    space_id: int
    name: str
    code: str | None
    required_percent: int

    model_config = {"from_attributes": True}    

class SlotCreate(BaseModel):
    subject_id: int
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    room: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class SlotBulkIn(BaseModel):
    slots: list[SlotCreate] = Field(min_length=1, max_length=100)


class SlotOut(BaseModel):
    id: int
    subject_id: int
    subject_name: str
    weekday: int
    start_time: time
    end_time: time
    room: str | None


class TodayOut(BaseModel):
    date: str
    weekday: int
    slots: list[SlotOut]    