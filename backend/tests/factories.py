"""Test data helpers. Kept out of conftest so tests can import them safely."""

import uuid

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Laboratory, Organization, OrganizationMembership, Project, User, UserRole
from app.permissions.catalog import ROLE_IDS


def make_org(db: Session) -> tuple[Organization, Laboratory]:
    org = Organization(name="Test Institute", slug=f"test-{uuid.uuid4().hex[:8]}", status="ACTIVE")
    db.add(org)
    db.flush()
    lab = Laboratory(organization_id=org.id, name="Test Lab", code="TL", status="ACTIVE")
    db.add(lab)
    db.flush()
    return org, lab


def make_user(
    db: Session,
    org: Organization,
    email: str,
    role_code: str,
    scope_type: str,
    scope_id: uuid.UUID,
) -> User:
    user = User(
        email=email,
        password_hash=hash_password("Correct-Horse-9"),
        full_name="Test User",
        status="ACTIVE",
    )
    db.add(user)
    db.flush()
    db.add(OrganizationMembership(organization_id=org.id, user_id=user.id, status="ACTIVE"))
    db.add(
        UserRole(
            user_id=user.id,
            role_id=ROLE_IDS[role_code],
            organization_id=org.id,
            scope_type=scope_type,
            scope_id=scope_id,
        )
    )
    db.flush()
    return user


def make_project(db: Session, org: Organization, lab: Laboratory, code: str) -> Project:
    project = Project(
        organization_id=org.id,
        laboratory_id=lab.id,
        code=code,
        name=code,
        description="",
        status="ACTIVE",
    )
    db.add(project)
    db.flush()
    return project
