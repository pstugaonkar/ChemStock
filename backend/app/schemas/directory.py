import uuid
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class AssignmentOut(BaseModel):
    id: uuid.UUID
    role_code: str
    scope_type: str
    scope_id: uuid.UUID
    scope_label: str


class UserAccountOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    status: str
    assignments: list[AssignmentOut]


class CreateUserRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=200)
    role_code: Literal["LAB_ADMIN", "PROJECT_LEAD", "PROJECT_COORDINATOR"]
    laboratory_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None


class UpdateUserRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    status: Literal["ACTIVE", "DISABLED"] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=200)


class AssignRoleRequest(BaseModel):
    role_code: Literal["LAB_ADMIN", "PROJECT_LEAD", "PROJECT_COORDINATOR"]
    laboratory_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None


class PermissionOut(BaseModel):
    code: str
    description: str
    module: str


class RoleOut(BaseModel):
    code: str
    name: str
    configurable: bool
    permissions: list[str]


class RolesResponse(BaseModel):
    catalog: list[PermissionOut]
    roles: list[RoleOut]


class UpdateRolePermissionsRequest(BaseModel):
    permissions: list[str] = Field(min_length=1)


class ProjectOption(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    status: str
    laboratory_id: uuid.UUID


class AuditEntry(BaseModel):
    id: uuid.UUID
    action: str
    entity_type: str
    entity_id: uuid.UUID
    actor_id: uuid.UUID | None
    created_at: str
    after: dict | None
