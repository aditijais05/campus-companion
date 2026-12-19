from app.security import create_access_token, hash_password, verify_password


def register(client, email="a@b.com", password="password123", name="Asha"):
    return client.post(
        "/auth/register", json={"email": email, "password": password, "name": name}
    )


def login(client, email="a@b.com", password="password123"):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_password_is_hashed_and_verifiable():
    hashed = hash_password("password123")
    assert hashed != "password123"
    assert verify_password("password123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_register_login_and_me(client):
    r = register(client)
    assert r.status_code == 201
    assert r.json()["email"] == "a@b.com"
    assert "password" not in r.text

    token = login(client).json()["access_token"]
    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Asha"


def test_duplicate_email_rejected_case_insensitively(client):
    register(client)
    assert register(client, email="A@B.com").status_code == 409


def test_wrong_password(client):
    register(client)
    assert login(client, password="wrongpass1").status_code == 401


def test_unknown_email(client):
    assert login(client, email="nobody@x.com").status_code == 401


def test_short_password_rejected(client):
    assert register(client, password="short").status_code == 422


def test_me_without_token(client):
    assert client.get("/me").status_code == 401


def test_me_with_garbage_token(client):
    r = client.get("/me", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401


def test_me_with_expired_token(client):
    register(client)
    token = create_access_token(1, expires_minutes=-1)
    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401