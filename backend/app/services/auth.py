import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_token,
    new_refresh_token,
    refresh_expiry,
    verify_password,
)
from app.models import (
    Laboratory,
    OrganizationMembership,
    Permission,
    ProjectMember,
    RefreshToken,
    RolePermission,
    User,
    UserRole,
)
from app.schemas.auth import (
    LaboratoryAccess,
    MeResponse,
    OrganizationAccess,
    ProjectAccess,
    TokenResponse,
)


def authenticate(db: Session, email: str, password: str) -> User:
    normalized = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized, User.deleted_at.is_(None)))
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    valid = verify_password(password, password_hash)
    if user is None or not valid:
        raise AppError("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)
    if user.status != "ACTIVE":
        raise AppError("ACCOUNT_DISABLED", "This account is disabled.", 403)
    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "ACTIVE",
        )
    )
    if membership is None:
        raise AppError("ACCOUNT_DISABLED", "This account is disabled.", 403)
    return user


def issue_tokens(db: Session, user: User) -> TokenResponse:
    access_token, expires_in = create_access_token(user.id)
    raw_refresh = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=refresh_expiry(),
        )
    )
    db.flush()
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=raw_refresh,
    )


def rotate_refresh_token(db: Session, raw_token: str) -> TokenResponse:
    token_hash = hash_token(raw_token)
    existing = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    now = datetime.now(timezone.utc)
    if existing is None or existing.expires_at <= now:
        raise AppError("INVALID_REFRESH", "Sign in again.", 401)
    if existing.revoked_at is not None:
        _revoke_all(db, existing.user_id, now)
        db.commit()
        raise AppError("INVALID_REFRESH", "Sign in again.", 401)

    existing.revoked_at = now
    user = db.get(User, existing.user_id)
    if user is None or user.deleted_at is not None or user.status != "ACTIVE":
        raise AppError("ACCOUNT_DISABLED", "This account is disabled.", 403)

    raw_refresh = new_refresh_token()
    replacement = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        expires_at=refresh_expiry(),
    )
    db.add(replacement)
    db.flush()
    existing.replaced_by_id = replacement.id
    access_token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=raw_refresh,
    )


def revoke_refresh_token(db: Session, raw_token: str) -> None:
    existing = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)))
    if existing is None or existing.revoked_at is not None:
        return
    existing.revoked_at = datetime.now(timezone.utc)


def load_me(db: Session, user_id: uuid.UUID) -> MeResponse:
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None or user.status != "ACTIVE":
        raise AppError("UNAUTHENTICATED", "Sign in again.", 401)

    membership = db.scalar(
        select(OrganizationMembership)
        .options(selectinload(OrganizationMembership.organization))
        .where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "ACTIVE",
        )
    )
    organization = membership.organization if membership else None

    assignments = db.scalars(
        select(UserRole).options(selectinload(UserRole.role)).where(UserRole.user_id == user.id)
    ).all()
    role_ids = {assignment.role_id for assignment in assignments}
    role_codes = sorted({assignment.role.code for assignment in assignments})

    permission_codes: list[str] = []
    if role_ids:
        permission_codes = sorted(
            db.scalars(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id.in_(role_ids))
            ).all()
        )

    lab_ids = [
        assignment.scope_id
        for assignment in assignments
        if assignment.scope_type == "LABORATORY" and assignment.role is not None
    ]
    laboratories: list[LaboratoryAccess] = []
    if lab_ids:
        labs = db.scalars(select(Laboratory).where(Laboratory.id.in_(lab_ids))).all()
        labs_by_id = {lab.id: lab for lab in labs}
        for assignment in assignments:
            if assignment.scope_type != "LABORATORY":
                continue
            lab = labs_by_id.get(assignment.scope_id)
            if lab is None or lab.deleted_at is not None:
                continue
            laboratories.append(
                LaboratoryAccess(
                    id=lab.id,
                    name=lab.name,
                    code=lab.code,
                    role_code=assignment.role.code,
                )
            )

    members = db.scalars(
        select(ProjectMember)
        .options(selectinload(ProjectMember.project))
        .where(ProjectMember.user_id == user.id)
    ).all()
    projects = [
        ProjectAccess(
            id=member.project.id,
            name=member.project.name,
            code=member.project.code,
            status=member.project.status,
            member_role=member.member_role,
            laboratory_id=member.project.laboratory_id,
        )
        for member in members
        if member.project.deleted_at is None
    ]
    projects.sort(key=lambda project: project.name)

    return MeResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        status=user.status,
        organization=(
            OrganizationAccess(id=organization.id, name=organization.name, slug=organization.slug)
            if organization and organization.deleted_at is None
            else None
        ),
        laboratories=laboratories,
        projects=projects,
        role_codes=role_codes,
        permissions=permission_codes,
    )


def revoke_user_sessions(db: Session, user_id: uuid.UUID) -> None:
    _revoke_all(db, user_id, datetime.now(timezone.utc))


def _revoke_all(db: Session, user_id: uuid.UUID, now: datetime) -> None:
    tokens = db.scalars(
        select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
    ).all()
    for token in tokens:
        token.revoked_at = now
