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


def test_create_space_makes_creator_the_owner(client):
    h = auth_headers(client, "a@x.com")
    space = make_space(client, h)
    assert space["role"] == "owner"
    assert len(space["invite_code"]) == 8
    spaces = client.get("/spaces", headers=h).json()
    assert [s["id"] for s in spaces] == [space["id"]]


def test_join_with_invite_code_is_case_insensitive(client):
    owner = auth_headers(client, "a@x.com", "Asha")
    member = auth_headers(client, "b@x.com", "Ben")
    space = make_space(client, owner)
    r = client.post(
        "/spaces/join",
        json={"invite_code": space["invite_code"].lower()},
        headers=member,
    )
    assert r.status_code == 200
    assert r.json()["role"] == "member"
    members = client.get(f"/spaces/{space['id']}/members", headers=member).json()
    assert {m["name"] for m in members} == {"Asha", "Ben"}


def test_joining_twice_does_not_duplicate(client):
    owner = auth_headers(client, "a@x.com", "Asha")
    member = auth_headers(client, "b@x.com", "Ben")
    space = make_space(client, owner)
    for _ in range(2):
        r = client.post(
            "/spaces/join", json={"invite_code": space["invite_code"]}, headers=member
        )
        assert r.status_code == 200
    members = client.get(f"/spaces/{space['id']}/members", headers=owner).json()
    assert len(members) == 2


def test_invalid_invite_code(client):
    h = auth_headers(client, "a@x.com")
    r = client.post("/spaces/join", json={"invite_code": "ZZZZZZZZ"}, headers=h)
    assert r.status_code == 404


def test_outsider_cannot_see_or_change_another_spaces_data(client):
    owner = auth_headers(client, "a@x.com", "Asha")
    outsider = auth_headers(client, "c@x.com", "Chris")
    space = make_space(client, owner)
    sid = space["id"]
    client.post(
        f"/spaces/{sid}/subjects",
        json={"name": "Maths"},
        headers=owner,
    )

    assert client.get(f"/spaces/{sid}/members", headers=outsider).status_code == 404
    assert client.get(f"/spaces/{sid}/subjects", headers=outsider).status_code == 404
    r = client.post(
        f"/spaces/{sid}/subjects", json={"name": "Hacked"}, headers=outsider
    )
    assert r.status_code == 404
    assert client.get("/spaces", headers=outsider).json() == []
    assert client.get("/subjects", headers=outsider).json() == []


def test_member_can_add_and_list_subjects(client):
    owner = auth_headers(client, "a@x.com")
    member = auth_headers(client, "b@x.com")
    space = make_space(client, owner)
    client.post(
        "/spaces/join", json={"invite_code": space["invite_code"]}, headers=member
    )
    r = client.post(
        f"/spaces/{space['id']}/subjects",
        json={"name": "Physics", "code": "PH101", "required_percent": 80},
        headers=member,
    )
    assert r.status_code == 201
    assert r.json()["required_percent"] == 80
    listed = client.get(f"/spaces/{space['id']}/subjects", headers=owner).json()
    assert [s["name"] for s in listed] == ["Physics"]


def test_subject_validation(client):
    h = auth_headers(client, "a@x.com")
    space = make_space(client, h)
    r = client.post(
        f"/spaces/{space['id']}/subjects",
        json={"name": "X", "required_percent": 0},
        headers=h,
    )
    assert r.status_code == 422


def test_all_subjects_spans_every_space_the_user_is_in(client):
    h = auth_headers(client, "a@x.com")
    s1 = make_space(client, h, "Class A")
    s2 = make_space(client, h, "Class B")
    client.post(f"/spaces/{s1['id']}/subjects", json={"name": "Maths"}, headers=h)
    client.post(f"/spaces/{s2['id']}/subjects", json={"name": "Physics"}, headers=h)
    names = [s["name"] for s in client.get("/subjects", headers=h).json()]
    assert names == ["Maths", "Physics"]


def test_spaces_require_login(client):
    assert client.get("/spaces").status_code == 401
    assert client.post("/spaces", json={"name": "X"}).status_code == 401