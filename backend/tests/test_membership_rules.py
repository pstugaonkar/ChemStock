import pytest
from sqlalchemy.exc import IntegrityError

from app.models import ProjectMember, UserRole
from app.permissions.catalog import ROLE_IDS
from tests.factories import make_org, make_project, make_user


def test_coordinator_is_limited_to_one_project(db):
    org, lab = make_org(db)
    first = make_project(db, org, lab, "P1")
    second = make_project(db, org, lab, "P2")
    coordinator = make_user(
        db,
        org,
        "coord@example.com",
        "PROJECT_COORDINATOR",
        "PROJECT",
        first.id,
    )
    db.add(
        ProjectMember(
            project_id=first.id,
            user_id=coordinator.id,
            member_role="PROJECT_COORDINATOR",
        )
    )
    db.commit()

    db.add(
        ProjectMember(
            project_id=second.id,
            user_id=coordinator.id,
            member_role="PROJECT_COORDINATOR",
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_lead_can_lead_multiple_projects(db):
    org, lab = make_org(db)
    first = make_project(db, org, lab, "L1")
    second = make_project(db, org, lab, "L2")
    lead = make_user(db, org, "lead@example.com", "PROJECT_LEAD", "PROJECT", first.id)
    db.add(
        UserRole(
            user_id=lead.id,
            role_id=ROLE_IDS["PROJECT_LEAD"],
            organization_id=org.id,
            scope_type="PROJECT",
            scope_id=second.id,
        )
    )
    db.add(ProjectMember(project_id=first.id, user_id=lead.id, member_role="PROJECT_LEAD"))
    db.add(ProjectMember(project_id=second.id, user_id=lead.id, member_role="PROJECT_LEAD"))
    db.commit()
    memberships = db.query(ProjectMember).filter(ProjectMember.user_id == lead.id).all()
    assert len(memberships) == 2


def test_a_project_has_one_lead(db):
    org, lab = make_org(db)
    project = make_project(db, org, lab, "ONE")
    first = make_user(db, org, "one@example.com", "PROJECT_LEAD", "PROJECT", project.id)
    second = make_user(db, org, "two@example.com", "PROJECT_LEAD", "PROJECT", project.id)
    db.add(ProjectMember(project_id=project.id, user_id=first.id, member_role="PROJECT_LEAD"))
    db.commit()
    db.add(ProjectMember(project_id=project.id, user_id=second.id, member_role="PROJECT_LEAD"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
