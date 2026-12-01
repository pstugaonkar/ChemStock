from tests.factories import make_org, make_project, make_user


def _login(client, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Correct-Horse-9"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _world(db):
    org, lab = make_org(db)
    water = make_project(db, org, lab, "W1")
    solvent = make_project(db, org, lab, "W2")
    head = make_user(db, org, "head@example.com", "LAB_HEAD", "LABORATORY", lab.id)
    db.commit()
    return lab, water, solvent, head


def test_head_creates_admin_and_admin_cannot_create_admin(client, db):
    lab, water, _solvent, _head = _world(db)
    head_headers = _login(client, "head@example.com")
    created = client.post(
        "/api/v1/users",
        headers=head_headers,
        json={
            "email": "admin@example.com",
            "full_name": "Lab Admin",
            "password": "Correct-Horse-9",
            "role_code": "LAB_ADMIN",
            "laboratory_id": str(lab.id),
        },
    )
    assert created.status_code == 201
    assert created.json()["assignments"][0]["role_code"] == "LAB_ADMIN"

    admin_headers = _login(client, "admin@example.com")
    denied = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "other-admin@example.com",
            "full_name": "Other Admin",
            "password": "Correct-Horse-9",
            "role_code": "LAB_ADMIN",
            "laboratory_id": str(lab.id),
        },
    )
    assert denied.status_code == 403

    staff = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "coord@example.com",
            "full_name": "Coordinator",
            "password": "Correct-Horse-9",
            "role_code": "PROJECT_COORDINATOR",
            "project_id": str(water.id),
        },
    )
    assert staff.status_code == 201
    visible = client.get("/api/v1/users", headers=admin_headers)
    emails = {row["email"] for row in visible.json()}
    assert "coord@example.com" in emails
    assert "head@example.com" not in emails


def test_coordinator_is_limited_to_one_project_and_lead_is_not(client, db):
    _lab, water, solvent, _head = _world(db)
    headers = _login(client, "head@example.com")
    coordinator = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "coord@example.com",
            "full_name": "Coordinator",
            "password": "Correct-Horse-9",
            "role_code": "PROJECT_COORDINATOR",
            "project_id": str(water.id),
        },
    )
    assert coordinator.status_code == 201
    second = client.post(
        f"/api/v1/users/{coordinator.json()['id']}/roles",
        headers=headers,
        json={"role_code": "PROJECT_COORDINATOR", "project_id": str(solvent.id)},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "COORDINATOR_LIMIT"

    lead = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "lead@example.com",
            "full_name": "Lead",
            "password": "Correct-Horse-9",
            "role_code": "PROJECT_LEAD",
            "project_id": str(water.id),
        },
    )
    assert lead.status_code == 201
    added = client.post(
        f"/api/v1/users/{lead.json()['id']}/roles",
        headers=headers,
        json={"role_code": "PROJECT_LEAD", "project_id": str(solvent.id)},
    )
    assert added.status_code == 200
    assert len(added.json()["assignments"]) == 2

    other = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "lead-two@example.com",
            "full_name": "Second Lead",
            "password": "Correct-Horse-9",
            "role_code": "PROJECT_LEAD",
            "project_id": str(water.id),
        },
    )
    assert other.status_code == 409
    assert other.json()["error"]["code"] == "LEAD_EXISTS"


def test_project_lead_cannot_list_users(client, db):
    lab, water, _solvent, _head = _world(db)
    lead = make_user(db, lab.organization, "lead@example.com", "PROJECT_LEAD", "PROJECT", water.id)
    from app.models import ProjectMember

    db.add(ProjectMember(project_id=water.id, user_id=lead.id, member_role="PROJECT_LEAD"))
    db.commit()
    headers = _login(client, "lead@example.com")
    response = client.get("/api/v1/users", headers=headers)
    assert response.status_code == 403


def test_head_can_change_admin_permissions_without_removing_own_access(client, db):
    _world(db)
    headers = _login(client, "head@example.com")
    roles = client.get("/api/v1/roles", headers=headers)
    assert roles.status_code == 200
    catalog = [item["code"] for item in roles.json()["catalog"]]
    admin_grants = next(role["permissions"] for role in roles.json()["roles"] if role["code"] == "LAB_ADMIN")
    reduced = [code for code in admin_grants if code != "inventory.manage"]
    updated = client.put(
        "/api/v1/roles/LAB_ADMIN/permissions",
        headers=headers,
        json={"permissions": reduced},
    )
    assert updated.status_code == 200
    assert "inventory.manage" not in updated.json()["permissions"]
    assert "inventory.manage" in catalog

    locked = client.put(
        "/api/v1/roles/LAB_HEAD/permissions",
        headers=headers,
        json={"permissions": ["inventory.read"]},
    )
    assert locked.status_code == 400
    assert locked.json()["error"]["code"] == "PROTECTED_PERMISSION"

    lead_change = client.put(
        "/api/v1/roles/PROJECT_LEAD/permissions",
        headers=headers,
        json={"permissions": ["projects.read_own"]},
    )
    assert lead_change.status_code == 403

    audit = client.get("/api/v1/audit-logs", headers=headers)
    assert audit.status_code == 200
    assert any(row["action"] == "role.permissions_updated" for row in audit.json())
