from datetime import date

from helpers import auth_headers, make_space, make_subject


def slot(subject_id, weekday=1, start="09:00", end="10:00", room=None):
    return {
        "subject_id": subject_id,
        "weekday": weekday,
        "start_time": start,
        "end_time": end,
        "room": room,
    }


def setup(client, email="a@x.com"):
    headers = auth_headers(client, email)
    space = make_space(client, headers)
    subject = make_subject(client, headers, space["id"])
    return headers, space, subject


def test_create_and_list_slot(client):
    h, _, subject = setup(client)
    r = client.post("/timetable/slots", json=slot(subject["id"], room="B12"), headers=h)
    assert r.status_code == 201
    assert r.json()["subject_name"] == "Maths"
    listed = client.get("/timetable/slots", headers=h).json()
    assert len(listed) == 1
    assert listed[0]["start_time"] == "09:00:00"


def test_end_must_be_after_start(client):
    h, _, subject = setup(client)
    r = client.post(
        "/timetable/slots",
        json=slot(subject["id"], start="10:00", end="09:00"),
        headers=h,
    )
    assert r.status_code == 422


def test_invalid_weekday(client):
    h, _, subject = setup(client)
    r = client.post("/timetable/slots", json=slot(subject["id"], weekday=7), headers=h)
    assert r.status_code == 422


def test_cannot_use_subject_from_a_space_you_are_not_in(client):
    _, _, subject = setup(client, "a@x.com")
    outsider = auth_headers(client, "c@x.com")
    r = client.post("/timetable/slots", json=slot(subject["id"]), headers=outsider)
    assert r.status_code == 404


def test_bulk_add(client):
    h, _, subject = setup(client)
    body = {
        "slots": [
            slot(subject["id"], weekday=0),
            slot(subject["id"], weekday=2),
            slot(subject["id"], weekday=4),
        ]
    }
    r = client.post("/timetable/slots/bulk", json=body, headers=h)
    assert r.status_code == 201
    assert len(r.json()) == 3
    assert len(client.get("/timetable/slots", headers=h).json()) == 3


def test_bulk_is_all_or_nothing(client):
    h, _, subject = setup(client)
    body = {"slots": [slot(subject["id"]), slot(99999)]}
    assert client.post("/timetable/slots/bulk", json=body, headers=h).status_code == 404
    assert client.get("/timetable/slots", headers=h).json() == []


def test_slots_are_private_to_each_user(client):
    a, space, subject = setup(client, "a@x.com")
    b = auth_headers(client, "b@x.com")
    code = space["invite_code"]
    client.post("/spaces/join", json={"invite_code": code}, headers=b)
    created = client.post("/timetable/slots", json=slot(subject["id"]), headers=a).json()
    assert client.get("/timetable/slots", headers=b).json() == []
    assert client.delete(f"/timetable/slots/{created['id']}", headers=b).status_code == 404
    assert len(client.get("/timetable/slots", headers=a).json()) == 1


def test_delete_own_slot(client):
    h, _, subject = setup(client)
    created = client.post("/timetable/slots", json=slot(subject["id"]), headers=h).json()
    assert client.delete(f"/timetable/slots/{created['id']}", headers=h).status_code == 204
    assert client.get("/timetable/slots", headers=h).json() == []


def test_today_returns_only_todays_slots_in_order(client, monkeypatch):
    # 22 Dec 2026 is a Tuesday, so weekday == 1
    monkeypatch.setattr("app.routers.timetable.today_ist", lambda: date(2026, 12, 22))
    h, _, subject = setup(client)
    for body in (
        slot(subject["id"], weekday=1, start="11:00", end="12:00"),
        slot(subject["id"], weekday=1, start="09:00", end="10:00"),
        slot(subject["id"], weekday=2, start="08:00", end="09:00"),
    ):
        client.post("/timetable/slots", json=body, headers=h)
    r = client.get("/timetable/today", headers=h).json()
    assert r["date"] == "2026-12-22"
    assert r["weekday"] == 1
    assert [s["start_time"] for s in r["slots"]] == ["09:00:00", "11:00:00"]


def test_timetable_requires_login(client):
    assert client.get("/timetable/today").status_code == 401
    assert client.get("/timetable/slots").status_code == 401