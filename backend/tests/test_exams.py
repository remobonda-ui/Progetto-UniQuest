import pytest

from app.models import Exam, SessionStatus, StudySession

PASSWORD = "password!"


def register(client, email="mario@example.com", username="Mario"):
    client.post("/api/auth/register", json={"username": username, "email": email, "password": PASSWORD})


def switch_to_other_user(client):
    client.post("/api/auth/logout")
    register(client, email="luigi@example.com", username="Luigi")


def create_exam(client, name="Analisi 1", cfu=6):
    return client.post("/api/exams", json={"name": name, "cfu": cfu})


def add_study_minutes(db, exam_id, minutes, status=SessionStatus.COMPLETED):
    exam = db.get(Exam, exam_id)
    db.add(StudySession(user_id=exam.user_id, exam_id=exam_id, study_minutes=minutes, status=status))
    db.commit()


@pytest.mark.parametrize(
    "method, url",
    [
        ("get", "/api/exams"),
        ("post", "/api/exams"),
        ("get", "/api/exams/1"),
        ("patch", "/api/exams/1"),
        ("delete", "/api/exams/1"),
    ],
)
def test_exams_require_login(client, method, url):
    assert client.request(method, url, json={}).status_code == 401


def test_create_exam(client):
    register(client)

    r = create_exam(client)

    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Analisi 1"
    assert body["cfu"] == 6
    assert body["passed"] is False
    assert body["grade"] is None
    assert body["honors"] is False
    assert body["monster_state"] == {"max_hp": 60, "current_hp": 60, "status": "vivo"}


@pytest.mark.parametrize("cfu", [0, 31])
def test_create_exam_invalid_cfu(client, cfu):
    register(client)

    r = create_exam(client, cfu=cfu)

    assert r.status_code == 422
    assert "cfu" in r.json()["errors"]


def test_create_exam_missing_name(client):
    register(client)

    r = client.post("/api/exams", json={"cfu": 6})

    assert r.status_code == 422
    assert "name" in r.json()["errors"]


def test_list_exams_empty(client):
    register(client)

    r = client.get("/api/exams")

    assert r.status_code == 200
    assert r.json() == []


def test_list_exams(client):
    register(client)
    create_exam(client, name="Analisi 1")
    create_exam(client, name="Fisica")

    r = client.get("/api/exams")

    assert r.status_code == 200
    assert [exam["name"] for exam in r.json()] == ["Analisi 1", "Fisica"]


def test_list_exams_shows_only_own_exams(client):
    register(client)
    create_exam(client)
    switch_to_other_user(client)

    assert client.get("/api/exams").json() == []


def test_list_exams_counts_study_minutes(client, db):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 90)
    add_study_minutes(db, exam_id, 30)

    exam = client.get("/api/exams").json()[0]

    assert exam["monster_state"]["current_hp"] == 58


def test_get_exam(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.get(f"/api/exams/{exam_id}")

    assert r.status_code == 200
    assert r.json()["name"] == "Analisi 1"


def test_get_exam_counts_study_minutes(client, db):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 120)

    r = client.get(f"/api/exams/{exam_id}")

    assert r.json()["monster_state"] == {"max_hp": 60, "current_hp": 58, "status": "vivo"}


@pytest.mark.parametrize("status", [SessionStatus.INTERRUPTED, SessionStatus.ACTIVE])
def test_only_completed_sessions_count(client, db, status):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 120)
    add_study_minutes(db, exam_id, 120, status=status)

    single = client.get(f"/api/exams/{exam_id}").json()
    listed = client.get("/api/exams").json()[0]
    updated = client.patch(f"/api/exams/{exam_id}", json={"name": "Analisi 2"}).json()

    for exam in (single, listed, updated):
        assert exam["monster_state"]["current_hp"] == 58


def test_exam_with_only_interrupted_sessions_is_listed(client, db):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 120, status=SessionStatus.INTERRUPTED)

    exams = client.get("/api/exams").json()

    assert len(exams) == 1
    assert exams[0]["monster_state"]["current_hp"] == 60


def test_monster_is_weakened_but_not_dead(client, db):
    register(client)
    exam_id = create_exam(client, cfu=1).json()["id"]
    add_study_minutes(db, exam_id, 6000)

    r = client.get(f"/api/exams/{exam_id}")

    assert r.json()["monster_state"] == {"max_hp": 10, "current_hp": 1, "status": "indebolito"}


def test_get_exam_not_found(client):
    register(client)

    assert client.get("/api/exams/999").status_code == 404


def test_get_exam_of_other_user(client):
    register(client)
    exam_id = create_exam(client).json()["id"]
    switch_to_other_user(client)

    assert client.get(f"/api/exams/{exam_id}").status_code == 404


def test_update_name_and_cfu(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"name": "Analisi 2", "cfu": 9})

    assert r.status_code == 200
    assert r.json()["name"] == "Analisi 2"
    assert r.json()["cfu"] == 9
    assert r.json()["monster_state"]["max_hp"] == 90


def test_update_keeps_study_minutes(client, db):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 120)

    r = client.patch(f"/api/exams/{exam_id}", json={"name": "Analisi 2"})

    assert r.json()["monster_state"]["current_hp"] == 58


def test_mark_passed_with_grade(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": 28})

    assert r.status_code == 200
    assert r.json()["passed"] is True
    assert r.json()["grade"] == 28
    assert r.json()["monster_state"] == {"max_hp": 60, "current_hp": 0, "status": "sconfitto"}


def test_mark_passed_with_honors(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": 30, "honors": True})

    assert r.status_code == 200
    assert r.json()["honors"] is True


def test_mark_passed_without_grade(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": True})

    assert r.status_code == 400


def test_honors_without_30_is_rejected(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": 28, "honors": True})

    assert r.status_code in (400, 422)


@pytest.mark.parametrize("grade", [17, 31])
def test_grade_out_of_range_is_rejected(client, grade):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": grade})

    assert r.status_code == 422


def test_mark_not_passed_clears_grade(client):
    register(client)
    exam_id = create_exam(client).json()["id"]
    client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": 30, "honors": True})

    r = client.patch(f"/api/exams/{exam_id}", json={"passed": False})

    assert r.status_code == 200
    assert r.json()["passed"] is False
    assert r.json()["grade"] is None
    assert r.json()["honors"] is False


def test_update_exam_of_other_user(client):
    register(client)
    exam_id = create_exam(client).json()["id"]
    switch_to_other_user(client)

    assert client.patch(f"/api/exams/{exam_id}", json={"name": "Hacked"}).status_code == 404


def test_delete_exam(client):
    register(client)
    exam_id = create_exam(client).json()["id"]

    r = client.delete(f"/api/exams/{exam_id}")

    assert r.status_code == 204
    assert client.get(f"/api/exams/{exam_id}").status_code == 404


def test_delete_exam_with_study_sessions(client, db):
    register(client)
    exam_id = create_exam(client).json()["id"]
    add_study_minutes(db, exam_id, 60)

    r = client.delete(f"/api/exams/{exam_id}")

    assert r.status_code == 204


def test_delete_exam_of_other_user(client):
    register(client)
    exam_id = create_exam(client).json()["id"]
    switch_to_other_user(client)

    assert client.delete(f"/api/exams/{exam_id}").status_code == 404
