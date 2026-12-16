from sqlalchemy import func, select

from app.database import seed_stored_exams
from app.models import DEFAULT_STORED_EXAMS, StoredExam


def names(response):
    return [exam["name"] for exam in response.json()]


def test_list_all_stored_exams(client):
    r = client.get("/api/stored-exams")

    assert r.status_code == 200
    assert names(r) == sorted(name for name, _ in DEFAULT_STORED_EXAMS)


def test_stored_exams_have_cfu(client):
    exams = {exam["name"]: exam["cfu"] for exam in client.get("/api/stored-exams").json()}

    assert exams == dict(DEFAULT_STORED_EXAMS)


def test_search_is_partial_and_case_insensitive(client):
    r = client.get("/api/stored-exams", params={"search": "BASI"})

    assert names(r) == ["Basi di Dati"]


def test_search_matches_a_word_in_the_middle(client):
    r = client.get("/api/stored-exams", params={"search": "generale"})

    assert names(r) == ["Fisica Generale"]


def test_search_without_results(client):
    r = client.get("/api/stored-exams", params={"search": "chimica"})

    assert r.status_code == 200
    assert r.json() == []


def test_search_ignores_spaces_around(client):
    r = client.get("/api/stored-exams", params={"search": "  basi  "})

    assert names(r) == ["Basi di Dati"]


def test_empty_search_is_rejected(client):
    assert client.get("/api/stored-exams", params={"search": ""}).status_code == 422


def test_seed_does_not_duplicate(client, db):
    seed_stored_exams(db)

    count = db.scalar(select(func.count()).select_from(StoredExam))

    assert count == len(DEFAULT_STORED_EXAMS)
