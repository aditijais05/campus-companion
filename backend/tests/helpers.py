def auth_headers(client, email, name="User"):
    client.post(
        "/auth/register",
        json={"email": email, "password": "password123", "name": name},
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": "password123"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_space(client, headers, name="CSE 2027"):
    r = client.post("/spaces", json={"name": name}, headers=headers)
    assert r.status_code == 201
    return r.json()


def make_subject(client, headers, space_id, name="Maths"):
    r = client.post(
        f"/spaces/{space_id}/subjects", json={"name": name}, headers=headers
    )
    assert r.status_code == 201
    return r.json()