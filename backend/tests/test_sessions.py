from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import SessionStatus, StudySession, User, UserBadge

PASSWORD = "password!"
ROME = ZoneInfo("Europe/Rome")


def register(client, email="mario@example.com", username="Mario"):
    client.post("/api/auth/register", json={"username": username, "email": email, "password": PASSWORD})


def switch_to_other_user(client):
    client.post("/api/auth/logout")
    register(client, email="luigi@example.com", username="Luigi")


def create_exam(client, name="Analisi 1", cfu=6):
    return client.post("/api/exams", json={"name": name, "cfu": cfu}).json()["id"]


def start(client, exam_id, planned_study_minutes=60, planned_break_minutes=10):
    return client.post(
        "/api/sessions/start",
        json={
            "exam_id": exam_id,
            "planned_study_minutes": planned_study_minutes,
            "planned_break_minutes": planned_break_minutes,
        },
    )


def started_minutes_ago(db, session_id, minutes):
    session = db.get(StudySession, session_id)
    session.started_at = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    db.commit()


def study(client, db, exam_id, minutes=60):
    session_id = start(client, exam_id).json()["id"]
    started_minutes_ago(db, session_id, minutes)
    return client.post("/api/sessions/end", json={"study_minutes": minutes})


def rome_noon(days_ago):
    day = datetime.now(ROME).date() - timedelta(days=days_ago)
    return datetime.combine(day, time(12), ROME)


def set_user(db, username="Mario", **fields):
    user = db.scalar(select(User).where(User.username == username))
    for name, value in fields.items():
        setattr(user, name, value)
    db.commit()
    return user


@pytest.mark.parametrize(
    "method, url",
    [
        ("post", "/api/sessions/start"),
        ("get", "/api/sessions/active"),
        ("post", "/api/sessions/end"),
        ("get", "/api/sessions"),
        ("get", "/api/sessions/1"),
    ],
)
def test_sessions_require_login(client, method, url):
    assert client.request(method, url, json={"exam_id": 1, "study_minutes": 0}).status_code == 401


def test_start_session(client):
    register(client)
    exam_id = create_exam(client)

    r = start(client, exam_id)

    assert r.status_code == 201
    assert r.json()["exam_id"] == exam_id
    assert r.json()["planned_study_minutes"] == 60
    assert r.json()["planned_break_minutes"] == 10
    assert r.json()["status"] == "attiva"
    assert r.json()["ended_at"] is None


@pytest.mark.parametrize(
    "planned_study, planned_break",
    [
        (14, 5),
        (61, 5),
        (25, 4),
        (25, 31),
    ],
)
def test_start_session_invalid_planned_minutes(client, planned_study, planned_break):
    register(client)
    exam_id = create_exam(client)

    r = start(client, exam_id, planned_study_minutes=planned_study, planned_break_minutes=planned_break)

    assert r.status_code == 422


def test_only_one_active_session_db_constraint(client, db):
    register(client)
    exam_id = create_exam(client)
    user = set_user(db)
    db.add(StudySession(user_id=user.id, exam_id=exam_id, status=SessionStatus.ACTIVE))
    db.commit()

    db.add(StudySession(user_id=user.id, exam_id=exam_id, status=SessionStatus.ACTIVE))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_start_session_unknown_exam(client):
    register(client)

    assert start(client, 999).status_code == 404


def test_session_exam_id_out_of_range(client):
    register(client)

    r = client.post(
        "/api/sessions/start",
        json={"exam_id": 2**31, "planned_study_minutes": 25, "planned_break_minutes": 5},
    )

    assert r.status_code == 422
    assert "exam_id" in r.json()["errors"]
    assert client.get(f"/api/sessions/{2**31}").status_code == 422


def test_start_session_on_other_users_exam(client):
    register(client)
    exam_id = create_exam(client)
    switch_to_other_user(client)

    assert start(client, exam_id).status_code == 404


def test_start_session_on_passed_exam(client):
    register(client)
    exam_id = create_exam(client)
    client.patch(f"/api/exams/{exam_id}", json={"passed": True, "grade": 28})

    assert start(client, exam_id).status_code == 400


def test_only_one_active_session(client):
    register(client)
    exam_id = create_exam(client)
    start(client, exam_id)

    assert start(client, exam_id).status_code == 409


def test_active_session(client):
    register(client)
    exam_id = create_exam(client)
    session_id = start(client, exam_id).json()["id"]

    r = client.get("/api/sessions/active")

    assert r.status_code == 200
    assert r.json()["id"] == session_id


def test_no_active_session(client):
    register(client)

    assert client.get("/api/sessions/active").status_code == 404


def test_end_without_active_session(client):
    register(client)

    assert client.post("/api/sessions/end", json={"study_minutes": 25}).status_code == 404


def test_end_session_completed(client, db):
    register(client)
    exam_id = create_exam(client, cfu=6)
    session_id = start(client, exam_id).json()["id"]
    started_minutes_ago(db, session_id, 70)

    r = client.post("/api/sessions/end", json={"study_minutes": 60, "break_minutes": 10})

    assert r.status_code == 200
    body = r.json()
    assert body["session"]["status"] == "completata"
    assert body["session"]["study_minutes"] == 60
    assert body["session"]["break_minutes"] == 10
    assert body["session"]["ended_at"] is not None
    assert body["exam"]["id"] == exam_id
    assert body["exam"]["monster_state"]["current_hp"] == 59
    assert body["current_streak"] == 1
    assert body["best_streak"] == 1
    assert body["newly_unlocked_badges"] == []


def test_end_session_saves_streak_on_user(client, db):
    register(client)
    exam_id = create_exam(client)

    study(client, db, exam_id)

    profile = client.get("/api/profile").json()
    assert profile["current_streak"] == 1
    assert profile["last_study_at"] is not None


def test_end_session_more_minutes_than_elapsed(client):
    register(client)
    exam_id = create_exam(client)
    start(client, exam_id)

    r = client.post("/api/sessions/end", json={"study_minutes": 25, "break_minutes": 5})

    assert r.status_code == 400
    assert client.get("/api/sessions/active").status_code == 200


def test_end_session_counts_breaks_in_elapsed_time(client, db):
    register(client)
    exam_id = create_exam(client)
    session_id = start(client, exam_id).json()["id"]
    started_minutes_ago(db, session_id, 30)

    r = client.post("/api/sessions/end", json={"study_minutes": 20, "break_minutes": 20})

    assert r.status_code == 400


def test_end_session_exceeds_planned_study(client, db):
    register(client)
    exam_id = create_exam(client)
    session_id = start(client, exam_id, planned_study_minutes=25, planned_break_minutes=5).json()["id"]
    started_minutes_ago(db, session_id, 90)

    r = client.post("/api/sessions/end", json={"study_minutes": 30, "break_minutes": 0})

    assert r.status_code == 400
    assert client.get("/api/sessions/active").status_code == 200


def test_end_session_exceeds_planned_break(client, db):
    register(client)
    exam_id = create_exam(client)
    session_id = start(client, exam_id, planned_study_minutes=25, planned_break_minutes=5).json()["id"]
    started_minutes_ago(db, session_id, 60)

    r = client.post("/api/sessions/end", json={"study_minutes": 25, "break_minutes": 10})

    assert r.status_code == 400


def test_end_session_break_before_study_finished(client, db):
    register(client)
    exam_id = create_exam(client)
    session_id = start(client, exam_id, planned_study_minutes=25, planned_break_minutes=5).json()["id"]
    started_minutes_ago(db, session_id, 25)

    r = client.post("/api/sessions/end", json={"study_minutes": 15, "break_minutes": 5})

    assert r.status_code == 400


def test_short_session_is_interrupted(client, db):
    register(client)
    exam_id = create_exam(client, cfu=1)
    session_id = start(client, exam_id).json()["id"]
    started_minutes_ago(db, session_id, 10)
    client.patch("/api/profile/settings", json={"minutes_per_hp": 10})

    r = client.post("/api/sessions/end", json={"study_minutes": 10})

    assert r.status_code == 200
    assert r.json()["session"]["status"] == "interrotta"
    assert r.json()["exam"]["monster_state"]["current_hp"] == 10
    assert r.json()["current_streak"] == 0


def test_can_start_again_after_ending(client, db):
    register(client)
    exam_id = create_exam(client)
    study(client, db, exam_id, minutes=10)

    assert start(client, exam_id).status_code == 201


def test_streak_continues_from_yesterday(client, db):
    register(client)
    exam_id = create_exam(client)
    set_user(db, last_study_at=rome_noon(days_ago=1), current_streak=3, best_streak=3)

    r = study(client, db, exam_id)

    assert r.json()["current_streak"] == 4
    assert r.json()["best_streak"] == 4


def test_streak_unchanged_on_same_day(client, db):
    register(client)
    exam_id = create_exam(client)
    set_user(db, last_study_at=datetime.now(timezone.utc), current_streak=3, best_streak=5)

    r = study(client, db, exam_id)

    assert r.json()["current_streak"] == 3
    assert r.json()["best_streak"] == 5


def test_streak_resets_after_a_gap(client, db):
    register(client)
    exam_id = create_exam(client)
    set_user(db, last_study_at=rome_noon(days_ago=3), current_streak=10, best_streak=10)

    r = study(client, db, exam_id)

    assert r.json()["current_streak"] == 1
    assert r.json()["best_streak"] == 10


def test_streak_badge_is_unlocked(client, db):
    register(client)
    exam_id = create_exam(client)
    user = set_user(db, last_study_at=rome_noon(days_ago=1), current_streak=6, best_streak=6)

    r = study(client, db, exam_id)

    assert r.json()["current_streak"] == 7
    assert r.json()["newly_unlocked_badges"] == ["streak_corta"]
    codes = db.scalars(select(UserBadge.code).where(UserBadge.user_id == user.id)).all()
    assert codes == ["streak_corta"]


def test_streak_badge_is_not_given_twice(client, db):
    register(client)
    exam_id = create_exam(client)
    user = set_user(db, last_study_at=rome_noon(days_ago=1), current_streak=7, best_streak=7)
    db.add(UserBadge(user_id=user.id, code="streak_corta"))
    db.commit()

    r = study(client, db, exam_id)

    assert r.status_code == 200
    assert r.json()["current_streak"] == 8
    assert r.json()["newly_unlocked_badges"] == []


def test_list_sessions(client, db):
    register(client)
    analisi = create_exam(client, name="Analisi 1")
    fisica = create_exam(client, name="Fisica")
    study(client, db, analisi)
    study(client, db, fisica)

    sessions = client.get("/api/sessions").json()

    assert [s["exam_id"] for s in sessions] == [fisica, analisi]


def test_list_sessions_shows_only_own(client, db):
    register(client)
    study(client, db, create_exam(client))
    switch_to_other_user(client)

    assert client.get("/api/sessions").json() == []


def test_list_sessions_by_exam(client, db):
    register(client)
    analisi = create_exam(client, name="Analisi 1")
    fisica = create_exam(client, name="Fisica")
    study(client, db, analisi)
    study(client, db, fisica)

    r = client.get(f"/api/sessions/{analisi}")

    assert r.status_code == 200
    assert [s["exam_id"] for s in r.json()] == [analisi]


def test_list_sessions_by_other_users_exam(client):
    register(client)
    exam_id = create_exam(client)
    switch_to_other_user(client)

    assert client.get(f"/api/sessions/{exam_id}").status_code == 404


def add_completed_minutes(db, exam_id, minutes, status=SessionStatus.COMPLETED):
    user = set_user(db)
    db.add(StudySession(user_id=user.id, exam_id=exam_id, study_minutes=minutes, status=status, ended_at=datetime.now(timezone.utc)))
    db.commit()


def test_ten_hours_badge_is_unlocked(client, db):
    register(client)
    exam_id = create_exam(client)
    add_completed_minutes(db, exam_id, 590)

    r = study(client, db, exam_id, minutes=15)

    assert r.json()["newly_unlocked_badges"] == ["dieci_ore"]


def test_ten_hours_badge_counts_all_exams(client, db):
    register(client)
    analisi = create_exam(client, name="Analisi 1")
    fisica = create_exam(client, name="Fisica")
    add_completed_minutes(db, analisi, 590)

    r = study(client, db, fisica, minutes=15)

    assert r.json()["newly_unlocked_badges"] == ["dieci_ore"]


def test_ten_hours_badge_ignores_interrupted_sessions(client, db):
    register(client)
    exam_id = create_exam(client)
    add_completed_minutes(db, exam_id, 500)
    add_completed_minutes(db, exam_id, 200, status=SessionStatus.INTERRUPTED)

    r = study(client, db, exam_id, minutes=15)

    assert r.json()["newly_unlocked_badges"] == []


def test_ten_hours_badge_is_not_given_twice(client, db):
    register(client)
    exam_id = create_exam(client)
    add_completed_minutes(db, exam_id, 700)
    study(client, db, exam_id, minutes=15)

    r = study(client, db, exam_id, minutes=15)

    assert r.json()["newly_unlocked_badges"] == []
