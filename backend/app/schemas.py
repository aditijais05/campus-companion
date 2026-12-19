from pydantic import BaseModel, EmailStr, Field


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