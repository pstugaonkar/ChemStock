import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: str


class LaboratoryAccess(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    role_code: str


class ProjectAccess(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    status: str
    member_role: str
    laboratory_id: uuid.UUID


class OrganizationAccess(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class MeResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    status: str
    organization: OrganizationAccess | None
    laboratories: list[LaboratoryAccess]
    projects: list[ProjectAccess]
    role_codes: list[str]
    permissions: list[str]


class HealthResponse(BaseModel):
    status: str
    time: datetime
