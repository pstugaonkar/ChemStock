"""Development accounts for the local laboratory.

Run from backend/: python -m app.seed
"""

import uuid
from datetime import date

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Laboratory,
    Organization,
    OrganizationMembership,
    Project,
    ProjectMember,
    User,
    UserRole,
)
from app.permissions.catalog import ROLE_IDS

ORG_ID = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1")
LAB_ID = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa2")
HEAD_ID = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1")
ADMIN_ID = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2")
LEAD_ID = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb3")
COORDINATOR_ID = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb4")
PROJECT_WATER = uuid.UUID("cccccccc-cccc-4ccc-8ccc-ccccccccccc1")
PROJECT_SOLVENT = uuid.UUID("cccccccc-cccc-4ccc-8ccc-ccccccccccc2")


def seed() -> None:
    db = SessionLocal()
    try:
        if db.get(Organization, ORG_ID) is not None:
            return
        password_hash = hash_password(settings.seed_password)
        db.add(Organization(id=ORG_ID, name="Kulstack Research Institute", slug="kulstack", status="ACTIVE"))
        db.add(
            Laboratory(
                id=LAB_ID,
                organization_id=ORG_ID,
                name="Central Chemical Laboratory",
                code="CCL",
                location="Main campus",
                status="ACTIVE",
            )
        )
        people = [
            (HEAD_ID, "head@chemstock.dev", "Laboratory Head", "LAB_HEAD"),
            (ADMIN_ID, "admin@chemstock.dev", "Laboratory Admin", "LAB_ADMIN"),
            (LEAD_ID, "lead@chemstock.dev", "Project Lead", "PROJECT_LEAD"),
            (COORDINATOR_ID, "coordinator@chemstock.dev", "Project Coordinator", "PROJECT_COORDINATOR"),
        ]
        for user_id, email, full_name, _role in people:
            db.add(
                User(
                    id=user_id,
                    email=email,
                    password_hash=password_hash,
                    full_name=full_name,
                    status="ACTIVE",
                )
            )
            db.add(
                OrganizationMembership(
                    organization_id=ORG_ID,
                    user_id=user_id,
                    status="ACTIVE",
                )
            )
        db.add(
            UserRole(
                user_id=HEAD_ID,
                role_id=ROLE_IDS["LAB_HEAD"],
                organization_id=ORG_ID,
                scope_type="LABORATORY",
                scope_id=LAB_ID,
            )
        )
        db.add(
            UserRole(
                user_id=ADMIN_ID,
                role_id=ROLE_IDS["LAB_ADMIN"],
                organization_id=ORG_ID,
                scope_type="LABORATORY",
                scope_id=LAB_ID,
            )
        )
        db.add(
            Project(
                id=PROJECT_WATER,
                organization_id=ORG_ID,
                laboratory_id=LAB_ID,
                code="WQS",
                name="Water Quality Study",
                description="Trace metals in campus water samples.",
                start_date=date(2026, 1, 6),
                end_date=date(2026, 12, 18),
                status="ACTIVE",
            )
        )
        db.add(
            Project(
                id=PROJECT_SOLVENT,
                organization_id=ORG_ID,
                laboratory_id=LAB_ID,
                code="SRS",
                name="Solvent Recovery Study",
                description="Recovery yields for common laboratory solvents.",
                start_date=date(2026, 3, 2),
                end_date=date(2026, 11, 27),
                status="ACTIVE",
            )
        )
        db.flush()
        for project_id in (PROJECT_WATER, PROJECT_SOLVENT):
            db.add(
                ProjectMember(
                    project_id=project_id,
                    user_id=LEAD_ID,
                    member_role="PROJECT_LEAD",
                    assigned_by=HEAD_ID,
                )
            )
            db.add(
                UserRole(
                    user_id=LEAD_ID,
                    role_id=ROLE_IDS["PROJECT_LEAD"],
                    organization_id=ORG_ID,
                    scope_type="PROJECT",
                    scope_id=project_id,
                )
            )
        db.add(
            ProjectMember(
                project_id=PROJECT_WATER,
                user_id=COORDINATOR_ID,
                member_role="PROJECT_COORDINATOR",
                assigned_by=LEAD_ID,
            )
        )
        db.add(
            UserRole(
                user_id=COORDINATOR_ID,
                role_id=ROLE_IDS["PROJECT_COORDINATOR"],
                organization_id=ORG_ID,
                scope_type="PROJECT",
                scope_id=PROJECT_WATER,
            )
        )
        db.commit()
        existing = db.scalar(select(User).where(User.email == "head@chemstock.dev"))
        if existing is None:
            raise RuntimeError("Seed did not persist the laboratory head")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
