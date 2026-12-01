from tests.factories import make_org, make_user


def test_login_me_refresh_and_logout(client, db):
    org, lab = make_org(db)
    user = make_user(db, org, "head@example.com", "LAB_HEAD", "LABORATORY", lab.id)
    db.commit()

    denied = client.post("/api/v1/auth/login", json={"email": "head@example.com", "password": "wrong"})
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "INVALID_CREDENTIALS"

    logged_in = client.post(
        "/api/v1/auth/login",
        json={"email": "head@example.com", "password": "Correct-Horse-9"},
    )
    assert logged_in.status_code == 200
    body = logged_in.json()
    assert body["token_type"] == "bearer"
    assert "chemstock_refresh" in logged_in.cookies

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    profile = me.json()
    assert profile["email"] == user.email
    assert profile["role_codes"] == ["LAB_HEAD"]
    assert "audit.read" in profile["permissions"]
    assert "requisitions.submit" not in profile["permissions"]
    assert profile["laboratories"][0]["code"] == "TL"
    assert profile["organization"]["name"] == "Test Institute"

    anonymous = client.get("/api/v1/auth/me")
    assert anonymous.status_code == 401

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"]})
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != body["refresh_token"]

    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"]})
    assert reused.status_code == 401

    revoked_family = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert revoked_family.status_code == 401

    logged_in_again = client.post(
        "/api/v1/auth/login",
        json={"email": "head@example.com", "password": "Correct-Horse-9"},
    )
    second = logged_in_again.json()["refresh_token"]
    logout = client.post("/api/v1/auth/logout", json={"refresh_token": second})
    assert logout.status_code == 204
    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": second})
    assert after_logout.status_code == 401


def test_disabled_user_cannot_sign_in(client, db):
    org, lab = make_org(db)
    user = make_user(db, org, "disabled@example.com", "LAB_ADMIN", "LABORATORY", lab.id)
    user.status = "DISABLED"
    db.commit()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "disabled@example.com", "password": "Correct-Horse-9"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCOUNT_DISABLED"


def test_unknown_email_matches_invalid_credentials(client, db):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "Correct-Horse-9"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
