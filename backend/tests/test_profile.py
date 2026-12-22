import pytest

from app.config import BADGES
from app.models import Exam, SessionStatus, StudySession, User, UserBadge

PASSWORD = "password!"


def register(client, email="mario@example.com", username="Mario"):
    client.post("/api/auth/register", json={"username": username, "email": email, "password": PASSWORD})


def switch_to_other_user(client):
    client.post("/api/auth/logout")
    register(client, email="luigi@example.com", username="Luigi")


def create_exam(client, name="Analisi 1", cfu=6):
    return client.post("/api/exams", json={"name": name, "cfu": cfu}).json()["id"]


def give_badge(db, username, code):
    user = db.query(User).filter_by(username=username).one()
    db.add(UserBadge(user_id=user.id, code=code))
    db.commit()


def add_study_minutes(db, exam_id, minutes):
    exam = db.get(Exam, exam_id)
    db.add(StudySession(user_id=exam.user_id, exam_id=exam_id, study_minutes=minutes, status=SessionStatus.COMPLETED))
    db.commit()


@pytest.mark.parametrize(
    "method, url",
    [("get", "/api/profile"), ("patch", "/api/profile/settings"), ("delete", "/api/profile")],
)
def test_profile_requires_login(client, method, url):
    assert client.request(method, url, json={"minutes_per_hp": 30}).status_code == 401


def test_profile_of_new_user(client):
    register(client)

    r = client.get("/api/profile")

    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "Mario"
    assert body["minutes_per_hp"] == 60
    assert body["current_streak"] == 0
    assert body["best_streak"] == 0
    assert body["last_study_at"] is None
    assert body["total_exams"] == 0
    assert body["passed_exams"] == 0
    assert body["unlocked_badges"] == []
    assert "password_hash" not in body


def test_profile_counts_exams(client):
    register(client)
    create_exam(client, name="Analisi 1")
    passed_id = create_exam(client, name="Fisica")
    client.patch(f"/api/exams/{passed_id}", json={"passed": True, "grade": 28})

    body = client.get("/api/profile").json()

    assert body["total_exams"] == 2
    assert body["passed_exams"] == 1


def test_profile_lists_badges(client, db):
    register(client)
    give_badge(db, "Mario", "streak_7")
    give_badge(db, "Mario", "ten_hours")

    body = client.get("/api/profile").json()

    assert sorted(body["unlocked_badges"]) == ["streak_7", "ten_hours"]


def test_profile_shows_only_own_data(client, db):
    register(client)
    create_exam(client)
    give_badge(db, "Mario", "streak_7")
    switch_to_other_user(client)

    body = client.get("/api/profile").json()

    assert body["username"] == "Luigi"
    assert body["total_exams"] == 0
    assert body["unlocked_badges"] == []


def test_update_settings(client):
    register(client)

    r = client.patch("/api/profile/settings", json={"minutes_per_hp": 30})

    assert r.status_code == 200
    assert r.json()["minutes_per_hp"] == 30
    assert client.get("/api/profile").json()["minutes_per_hp"] == 30


@pytest.mark.parametrize("minutes", [10, 60])
def test_update_settings_limits_are_allowed(client, minutes):
    register(client)

    r = client.patch("/api/profile/settings", json={"minutes_per_hp": minutes})

    assert r.status_code == 200
    assert r.json()["minutes_per_hp"] == minutes


@pytest.mark.parametrize("minutes", [9, 61, 0, -5])
def test_update_settings_out_of_range(client, minutes):
    register(client)

    r = client.patch("/api/profile/settings", json={"minutes_per_hp": minutes})

    assert r.status_code == 422
    assert "minutes_per_hp" in r.json()["errors"]


def test_update_settings_missing_field(client):
    register(client)

    r = client.patch("/api/profile/settings", json={})

    assert r.status_code == 422
    assert "minutes_per_hp" in r.json()["errors"]


def test_update_settings_returns_full_profile(client, db):
    register(client)
    create_exam(client)
    give_badge(db, "Mario", "streak_7")

    body = client.patch("/api/profile/settings", json={"minutes_per_hp": 30}).json()

    assert body["total_exams"] == 1
    assert body["unlocked_badges"] == ["streak_7"]


def test_settings_change_monster_damage(client, db):
    register(client)
    exam_id = create_exam(client, cfu=6)
    add_study_minutes(db, exam_id, 60)

    assert client.get(f"/api/exams/{exam_id}").json()["monster_state"]["current_hp"] == 59

    client.patch("/api/profile/settings", json={"minutes_per_hp": 30})

    assert client.get(f"/api/exams/{exam_id}").json()["monster_state"]["current_hp"] == 58


def test_badges_require_login(client):
    assert client.get("/api/profile/badges").status_code == 401


def test_badges_lists_all_badges_locked(client):
    register(client)

    r = client.get("/api/profile/badges")

    assert r.status_code == 200
    assert [badge["code"] for badge in r.json()] == list(BADGES)
    for badge in r.json():
        assert badge["name"] == BADGES[badge["code"]]["name"]
        assert badge["description"] == BADGES[badge["code"]]["description"]
        assert badge["unlocked"] is False
        assert badge["earned_at"] is None


def test_badges_marks_unlocked_ones(client, db):
    register(client)
    give_badge(db, "Mario", "streak_corta")

    badges = {badge["code"]: badge for badge in client.get("/api/profile/badges").json()}

    assert badges["streak_corta"]["unlocked"] is True
    assert badges["streak_corta"]["earned_at"] is not None
    assert badges["streak_lunga"]["unlocked"] is False


def test_badges_shows_only_own(client, db):
    register(client)
    give_badge(db, "Mario", "streak_corta")
    switch_to_other_user(client)

    badges = client.get("/api/profile/badges").json()

    assert all(badge["unlocked"] is False for badge in badges)


def test_delete_account_removes_user_and_data(client, db):
    register(client)
    exam_id = create_exam(client)
    add_study_minutes(db, exam_id, 60)
    give_badge(db, "Mario", "streak_corta")
    user_id = db.query(User).filter_by(username="Mario").one().id

    r = client.delete("/api/profile")

    assert r.status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    db.expire_all()
    assert db.get(User, user_id) is None
    assert db.query(Exam).filter_by(user_id=user_id).all() == []
    assert db.query(StudySession).filter_by(user_id=user_id).all() == []
    assert db.query(UserBadge).filter_by(user_id=user_id).all() == []


def test_delete_account_does_not_affect_other_users(client, db):
    register(client)
    create_exam(client)
    switch_to_other_user(client)
    create_exam(client, name="Fisica")

    r = client.delete("/api/profile")

    assert r.status_code == 204
    assert db.query(User).filter_by(username="Mario").one_or_none() is not None
    assert len(db.query(Exam).all()) == 1
