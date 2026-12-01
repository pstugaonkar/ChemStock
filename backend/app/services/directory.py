import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.core.security import hash_password
from app.models import (
    AuditLog,
    Laboratory,
    OrganizationMembership,
    Permission,
    Project,
    ProjectMember,
    RolePermission,
    User,
    UserRole,
)
from app.permissions.catalog import PERMISSIONS, ROLE_IDS, ROLE_NAMES, permission_id
from app.schemas.auth import MeResponse
from app.schemas.directory import (
    AssignmentOut,
    AuditEntry,
    ProjectOption,
    RoleOut,
    RolesResponse,
    PermissionOut,
    UserAccountOut,
)
from app.services.audit import record_audit
from app.services.auth import revoke_user_sessions

CONFIGURABLE_ROLES = {"LAB_HEAD", "LAB_ADMIN"}
PROTECTED_HEAD_PERMISSION = "users.manage_admins"
GRANTABLE = {
    "LAB_ADMIN": "users.manage_admins",
    "PROJECT_LEAD": "users.manage_project_staff",
    "PROJECT_COORDINATOR": "users.manage_project_staff",
}


def list_users(db: Session, actor: MeResponse) -> list[UserAccountOut]:
    org_id = _org_id(actor)
    users = db.scalars(
        select(User)
        .join(OrganizationMembership, OrganizationMembership.user_id == User.id)
        .where(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.status == "ACTIVE",
            User.deleted_at.is_(None),
            User.id != actor.id,
        )
        .options(selectinload(User.role_assignments).selectinload(UserRole.role))
        .order_by(User.full_name)
    ).all()
    visible = [user for user in users if _can_touch(actor, {item.role.code for item in user.role_assignments})]
    return [_account(db, user) for user in visible]


def create_user(
    db: Session,
    actor: MeResponse,
    *,
    email: str,
    full_name: str,
    password: str,
    role_code: str,
    laboratory_id: uuid.UUID | None,
    project_id: uuid.UUID | None,
) -> UserAccountOut:
    _require_grant(actor, role_code)
    normalized = email.strip().lower()
    if db.scalar(select(User.id).where(User.email == normalized)) is not None:
        raise AppError("EMAIL_IN_USE", "An account with this email already exists.", 409)
    user = User(email=normalized, full_name=full_name.strip(), password_hash=hash_password(password), status="ACTIVE")
    db.add(user)
    db.flush()
    db.add(OrganizationMembership(organization_id=_org_id(actor), user_id=user.id, status="ACTIVE"))
    _assign(db, actor, user, role_code, laboratory_id, project_id)
    record_audit(
        db,
        organization_id=_org_id(actor),
        actor_id=actor.id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        after={"email": user.email, "full_name": user.full_name, "role_code": role_code},
    )
    db.refresh(user)
    return _account(db, user)


def update_user(
    db: Session,
    actor: MeResponse,
    user_id: uuid.UUID,
    *,
    full_name: str | None,
    status: str | None,
    password: str | None,
) -> UserAccountOut:
    if user_id == actor.id:
        raise AppError("FORBIDDEN", "You cannot change your own account here.", 403)
    user = _load_user(db, actor, user_id)
    _require_touch(actor, {item.role.code for item in user.role_assignments})
    before = {"full_name": user.full_name, "status": user.status}
    if full_name is not None:
        user.full_name = full_name.strip()
    if status is not None and status != user.status:
        user.status = status
        revoke_user_sessions(db, user.id)
    if password is not None:
        user.password_hash = hash_password(password)
        revoke_user_sessions(db, user.id)
    record_audit(
        db,
        organization_id=_org_id(actor),
        actor_id=actor.id,
        action="user.updated",
        entity_type="user",
        entity_id=user.id,
        before=before,
        after={"full_name": user.full_name, "status": user.status, "password_reset": password is not None},
    )
    return _account(db, user)


def assign_role(
    db: Session,
    actor: MeResponse,
    user_id: uuid.UUID,
    *,
    role_code: str,
    laboratory_id: uuid.UUID | None,
    project_id: uuid.UUID | None,
) -> UserAccountOut:
    if user_id == actor.id:
        raise AppError("FORBIDDEN", "You cannot change your own account here.", 403)
    user = _load_user(db, actor, user_id)
    _require_touch(actor, {item.role.code for item in user.role_assignments})
    _require_grant(actor, role_code)
    _assign(db, actor, user, role_code, laboratory_id, project_id)
    record_audit(
        db,
        organization_id=_org_id(actor),
        actor_id=actor.id,
        action="role.assigned",
        entity_type="user",
        entity_id=user.id,
        after={"role_code": role_code, "project_id": str(project_id) if project_id else None},
    )
    return _account(db, user)


def remove_role(db: Session, actor: MeResponse, user_id: uuid.UUID, assignment_id: uuid.UUID) -> UserAccountOut:
    if user_id == actor.id:
        raise AppError("FORBIDDEN", "You cannot change your own account here.", 403)
    user = _load_user(db, actor, user_id)
    assignment = next((item for item in user.role_assignments if item.id == assignment_id), None)
    if assignment is None:
        raise AppError("NOT_FOUND", "Role assignment not found.", 404)
    _require_grant(actor, assignment.role.code)
    _require_touch(actor, {item.role.code for item in user.role_assignments})
    if assignment.scope_type == "PROJECT":
        db.execute(
            delete(ProjectMember).where(
                ProjectMember.user_id == user.id,
                ProjectMember.project_id == assignment.scope_id,
                ProjectMember.member_role == assignment.role.code,
            )
        )
    db.delete(assignment)
    record_audit(
        db,
        organization_id=_org_id(actor),
        actor_id=actor.id,
        action="role.removed",
        entity_type="user",
        entity_id=user.id,
        before={"role_code": assignment.role.code, "scope_id": str(assignment.scope_id)},
    )
    db.flush()
    return _account(db, user)


def list_projects(db: Session, actor: MeResponse) -> list[ProjectOption]:
    lab_ids = _lab_ids(actor)
    if not lab_ids:
        return []
    projects = db.scalars(
        select(Project)
        .where(
            Project.organization_id == _org_id(actor),
            Project.laboratory_id.in_(lab_ids),
            Project.deleted_at.is_(None),
        )
        .order_by(Project.name)
    ).all()
    return [
        ProjectOption(
            id=project.id,
            name=project.name,
            code=project.code,
            status=project.status,
            laboratory_id=project.laboratory_id,
        )
        for project in projects
    ]


def list_roles(db: Session) -> RolesResponse:
    catalog = [
        PermissionOut(code=code, description=description, module=module) for code, description, module in PERMISSIONS
    ]
    granted: dict[str, list[str]] = {code: [] for code in ROLE_IDS}
    rows = db.execute(
        select(RolePermission.role_id, Permission.code).join(
            Permission, Permission.id == RolePermission.permission_id
        )
    ).all()
    role_by_id = {value: key for key, value in ROLE_IDS.items()}
    for role_id, code in rows:
        role_code = role_by_id.get(role_id)
        if role_code:
            granted[role_code].append(code)
    roles = [
        RoleOut(
            code=code,
            name=ROLE_NAMES[code],
            configurable=code in CONFIGURABLE_ROLES,
            permissions=sorted(set(granted[code])),
        )
        for code in ROLE_IDS
    ]
    return RolesResponse(catalog=catalog, roles=roles)


def update_role_permissions(db: Session, actor: MeResponse, role_code: str, permissions: list[str]) -> RoleOut:
    if role_code not in CONFIGURABLE_ROLES:
        raise AppError("FORBIDDEN", "Only Laboratory Head and Laboratory Admin access can be changed.", 403)
    known = {code for code, _description, _module in PERMISSIONS}
    requested = list(dict.fromkeys(permissions))
    unknown = [code for code in requested if code not in known]
    if unknown:
        raise AppError("INVALID_PERMISSIONS", "One or more permissions are unknown.", 400)
    if role_code == "LAB_HEAD" and PROTECTED_HEAD_PERMISSION not in requested:
        raise AppError(
            "PROTECTED_PERMISSION",
            "Laboratory Head must keep the ability to manage administrator accounts.",
            400,
        )
    role_id = ROLE_IDS[role_code]
    current = set(
        db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role_id)
        ).all()
    )
    db.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
    db.add_all(
        [RolePermission(role_id=role_id, permission_id=permission_id(code)) for code in requested]
    )
    record_audit(
        db,
        organization_id=_org_id(actor),
        actor_id=actor.id,
        action="role.permissions_updated",
        entity_type="role",
        entity_id=role_id,
        before={"permissions": sorted(current)},
        after={"role_code": role_code, "permissions": sorted(requested)},
    )
    return RoleOut(code=role_code, name=ROLE_NAMES[role_code], configurable=True, permissions=sorted(requested))


def list_audit(db: Session, actor: MeResponse, limit: int = 30) -> list[AuditEntry]:
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.organization_id == _org_id(actor))
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    ).all()
    return [
        AuditEntry(
            id=row.id,
            action=row.action,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            actor_id=row.actor_id,
            created_at=row.created_at.isoformat(),
            after=row.after,
        )
        for row in rows
    ]


def _assign(
    db: Session,
    actor: MeResponse,
    user: User,
    role_code: str,
    laboratory_id: uuid.UUID | None,
    project_id: uuid.UUID | None,
) -> None:
    if role_code == "LAB_ADMIN":
        if laboratory_id is None:
            raise AppError("LABORATORY_REQUIRED", "Choose a laboratory.", 400)
        _require_lab(db, actor, laboratory_id)
        scope_type = "LABORATORY"
        scope_id = laboratory_id
    else:
        if project_id is None:
            raise AppError("PROJECT_REQUIRED", "Choose a project.", 400)
        project = _require_project(db, actor, project_id)
        _guard_project_rules(db, user.id, project.id, role_code)
        scope_type = "PROJECT"
        scope_id = project.id
        db.add(
            ProjectMember(
                project_id=project.id,
                user_id=user.id,
                member_role=role_code,
                assigned_by=actor.id,
            )
        )
    existing = db.scalar(
        select(UserRole.id).where(
            UserRole.user_id == user.id,
            UserRole.role_id == ROLE_IDS[role_code],
            UserRole.scope_type == scope_type,
            UserRole.scope_id == scope_id,
        )
    )
    if existing is not None:
        raise AppError("ROLE_EXISTS", "This role is already assigned.", 409)
    db.add(
        UserRole(
            user_id=user.id,
            role_id=ROLE_IDS[role_code],
            organization_id=_org_id(actor),
            scope_type=scope_type,
            scope_id=scope_id,
        )
    )
    db.flush()


def _guard_project_rules(db: Session, user_id: uuid.UUID, project_id: uuid.UUID, role_code: str) -> None:
    member = db.scalar(
        select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
    )
    if member is not None:
        raise AppError("ALREADY_ON_PROJECT", "This person is already on that project.", 409)
    if role_code == "PROJECT_COORDINATOR":
        other = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.user_id == user_id,
                ProjectMember.member_role == "PROJECT_COORDINATOR",
            )
        )
        if other is not None:
            raise AppError("COORDINATOR_LIMIT", "A coordinator can belong to only one project.", 409)
    if role_code == "PROJECT_LEAD":
        lead = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.project_id == project_id,
                ProjectMember.member_role == "PROJECT_LEAD",
            )
        )
        if lead is not None:
            raise AppError("LEAD_EXISTS", "This project already has a lead.", 409)


def _account(db: Session, user: User) -> UserAccountOut:
    assignments = db.scalars(
        select(UserRole).options(selectinload(UserRole.role)).where(UserRole.user_id == user.id)
    ).all()
    lab_ids = [item.scope_id for item in assignments if item.scope_type == "LABORATORY"]
    project_ids = [item.scope_id for item in assignments if item.scope_type == "PROJECT"]
    labs = {}
    if lab_ids:
        labs = {lab.id: lab.name for lab in db.scalars(select(Laboratory).where(Laboratory.id.in_(lab_ids))).all()}
    projects = {}
    if project_ids:
        projects = {project.id: project.name for project in db.scalars(select(Project).where(Project.id.in_(project_ids))).all()}
    rendered = []
    for item in assignments:
        label = labs.get(item.scope_id) if item.scope_type == "LABORATORY" else projects.get(item.scope_id)
        rendered.append(
            AssignmentOut(
                id=item.id,
                role_code=item.role.code,
                scope_type=item.scope_type,
                scope_id=item.scope_id,
                scope_label=label or "",
            )
        )
    rendered.sort(key=lambda item: (item.role_code, item.scope_label))
    return UserAccountOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        status=user.status,
        assignments=rendered,
    )


def _load_user(db: Session, actor: MeResponse, user_id: uuid.UUID) -> User:
    user = db.scalar(
        select(User)
        .join(OrganizationMembership, OrganizationMembership.user_id == User.id)
        .where(
            User.id == user_id,
            User.deleted_at.is_(None),
            OrganizationMembership.organization_id == _org_id(actor),
            OrganizationMembership.status == "ACTIVE",
        )
        .options(selectinload(User.role_assignments).selectinload(UserRole.role))
    )
    if user is None:
        raise AppError("NOT_FOUND", "Account not found.", 404)
    return user


def _can_touch(actor: MeResponse, role_codes: set[str]) -> bool:
    if "LAB_HEAD" in role_codes:
        return False
    if "LAB_ADMIN" in role_codes and "users.manage_admins" not in actor.permissions:
        return False
    if not role_codes:
        return "users.manage_admins" in actor.permissions
    project_roles = role_codes & {"PROJECT_LEAD", "PROJECT_COORDINATOR"}
    if project_roles and "users.manage_project_staff" not in actor.permissions and "users.manage_admins" not in actor.permissions:
        return False
    return True


def _require_touch(actor: MeResponse, role_codes: set[str]) -> None:
    if not _can_touch(actor, role_codes):
        raise AppError("FORBIDDEN", "This account cannot be changed with your role.", 403)


def _require_grant(actor: MeResponse, role_code: str) -> None:
    required = GRANTABLE.get(role_code)
    if required is None or required not in actor.permissions:
        raise AppError("FORBIDDEN", "You cannot assign that role.", 403)


def _require_lab(db: Session, actor: MeResponse, laboratory_id: uuid.UUID) -> Laboratory:
    if laboratory_id not in _lab_ids(actor):
        raise AppError("FORBIDDEN", "Choose a laboratory in your scope.", 403)
    laboratory = db.get(Laboratory, laboratory_id)
    if laboratory is None or laboratory.deleted_at is not None or laboratory.organization_id != _org_id(actor):
        raise AppError("NOT_FOUND", "Laboratory not found.", 404)
    return laboratory


def _require_project(db: Session, actor: MeResponse, project_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.deleted_at is not None or project.organization_id != _org_id(actor):
        raise AppError("NOT_FOUND", "Project not found.", 404)
    if project.laboratory_id not in _lab_ids(actor):
        raise AppError("FORBIDDEN", "Choose a project in your laboratory.", 403)
    return project


def _org_id(actor: MeResponse) -> uuid.UUID:
    if actor.organization is None:
        raise AppError("FORBIDDEN", "You do not have access to this action.", 403)
    return actor.organization.id


def _lab_ids(actor: MeResponse) -> set[uuid.UUID]:
    return {laboratory.id for laboratory in actor.laboratories}
