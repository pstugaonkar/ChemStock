import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_any_permission
from app.core.database import get_db
from app.schemas.auth import MeResponse
from app.schemas.directory import (
    AssignRoleRequest,
    AuditEntry,
    CreateUserRequest,
    ProjectOption,
    RoleOut,
    RolesResponse,
    UpdateRolePermissionsRequest,
    UpdateUserRequest,
    UserAccountOut,
)
from app.services import directory

router = APIRouter(tags=["directory"])


@router.get("/users", response_model=list[UserAccountOut])
def list_users(
    current: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> list[UserAccountOut]:
    return directory.list_users(db, current)


@router.post("/users", response_model=UserAccountOut, status_code=201)
def create_user(
    payload: CreateUserRequest,
    current: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> UserAccountOut:
    return directory.create_user(
        db,
        current,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        role_code=payload.role_code,
        laboratory_id=payload.laboratory_id,
        project_id=payload.project_id,
    )


@router.patch("/users/{user_id}", response_model=UserAccountOut)
def update_user(
    user_id: uuid.UUID,
    payload: UpdateUserRequest,
    current: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> UserAccountOut:
    return directory.update_user(
        db,
        current,
        user_id,
        full_name=payload.full_name,
        status=payload.status,
        password=payload.password,
    )


@router.post("/users/{user_id}/roles", response_model=UserAccountOut)
def assign_role(
    user_id: uuid.UUID,
    payload: AssignRoleRequest,
    current: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> UserAccountOut:
    return directory.assign_role(
        db,
        current,
        user_id,
        role_code=payload.role_code,
        laboratory_id=payload.laboratory_id,
        project_id=payload.project_id,
    )


@router.delete("/users/{user_id}/roles/{assignment_id}", response_model=UserAccountOut)
def remove_role(
    user_id: uuid.UUID,
    assignment_id: uuid.UUID,
    current: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> UserAccountOut:
    return directory.remove_role(db, current, user_id, assignment_id)


@router.get("/projects", response_model=list[ProjectOption])
def list_projects(
    current: MeResponse = Depends(require_any_permission("users.manage_project_staff", "projects.manage")),
    db: Session = Depends(get_db),
) -> list[ProjectOption]:
    return directory.list_projects(db, current)


@router.get("/roles", response_model=RolesResponse)
def list_roles(
    _: MeResponse = Depends(require_any_permission("users.manage_admins", "users.manage_project_staff")),
    db: Session = Depends(get_db),
) -> RolesResponse:
    return directory.list_roles(db)


@router.put("/roles/{role_code}/permissions", response_model=RoleOut)
def update_role_permissions(
    role_code: str,
    payload: UpdateRolePermissionsRequest,
    current: MeResponse = Depends(require_any_permission("users.manage_admins")),
    db: Session = Depends(get_db),
) -> RoleOut:
    return directory.update_role_permissions(db, current, role_code, payload.permissions)


@router.get("/audit-logs", response_model=list[AuditEntry])
def list_audit(
    current: MeResponse = Depends(require_any_permission("audit.read")),
    db: Session = Depends(get_db),
) -> list[AuditEntry]:
    return directory.list_audit(db, current)
