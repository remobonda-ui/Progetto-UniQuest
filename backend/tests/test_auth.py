from sqlalchemy import select

from app.models import User

VALID_PASSWORD = "password!"

def register(client, email="mario@example.com", password=VALID_PASSWORD, **extra):
    data = {"username": "Mario", "email": email, "password": password}
    data.update(extra)
    return client.post("/api/auth/register", json=data)


def login(client, email="mario@example.com", password=VALID_PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})

def test_register_ok(client):
    r = register(client)

    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "Mario"
    assert body["email"] == "mario@example.com"
    assert "password_hash" not in body
    assert "access_token" in r.cookies

def test_register_logs_in(client):
    register(client)
    r = client.get("/api/auth/me")

    assert r.status_code == 200
    assert r.json()["email"] == "mario@example.com"

def test_password_is_stored_hashed(client, db):
    register(client)
    user = db.scalar(select(User).where(User.email == "mario@example.com"))

    assert user.password_hash != VALID_PASSWORD
    assert user.password_hash.startswith("$argon2")

def test_email_is_saved_lowercase(client):
    r = register(client, email="Mario@Example.COM")
    assert r.json()["email"] == "mario@example.com"

def test_duplicate_email(client):
    register(client)
    r = register(client, email="MARIO@example.com")

    assert r.status_code == 409

def test_duplicate_username(client):
    register(client)
    r = register(client, email="other@example.com")

    assert r.status_code == 409

def test_duplicate_username_case_insensitive(client):
    register(client)
    r = register(client, email="other@example.com", username="mario")

    assert r.status_code == 409

def test_blank_username_rejected(client):
    r = register(client, username="   ")

    assert r.status_code == 422
    assert "username" in r.json()["errors"]

def test_username_too_long(client):
    r = register(client, username="a" * 51)

    assert r.status_code == 422
    assert "username" in r.json()["errors"]

def test_password_too_short(client):
    r = register(client, password="ab!")

    assert r.status_code == 422
    assert "password" in r.json()["errors"]

def test_password_without_special_character(client):
    r = register(client, password="password1")

    assert r.status_code == 422
    assert "carattere speciale" in r.json()["errors"]["password"]

def test_password_space_is_not_special_character(client):
    r = register(client, password="password 1")

    assert r.status_code == 422
    assert "carattere speciale" in r.json()["errors"]["password"]

def test_invalid_email(client):
    r = register(client, email="not-an-email")

    assert r.status_code == 422
    assert "email" in r.json()["errors"]

def test_invalid_email_message_is_in_italian(client):
    r = register(client, email="a@b")

    assert r.status_code == 422
    assert r.json()["errors"]["email"] == "Indirizzo email non valido"

def test_missing_field(client):
    r = client.post("/api/auth/register", json={"email": "mario@example.com"})

    assert r.status_code == 422
    assert "username" in r.json()["errors"]

def test_error_does_not_echo_the_password(client):
    r = register(client, password="secret12")

    assert "secret12" not in r.text

def test_login_ok(client):
    register(client)
    client.post("/api/auth/logout")

    r = login(client)

    assert r.status_code == 200
    assert "access_token" in r.cookies
    assert client.get("/api/auth/me").status_code == 200


def test_login_email_is_case_insensitive(client):
    register(client)
    assert login(client, email="MARIO@EXAMPLE.COM").status_code == 200


def test_login_wrong_password(client):
    register(client)
    client.post("/api/auth/logout")

    r = login(client, password="wrong-password!")

    assert r.status_code == 401
    assert r.json()["detail"] == "Credenziali non valide"


def test_login_unknown_email_gives_same_message(client):
    r = login(client, email="nobody@example.com")

    assert r.status_code == 401
    assert r.json()["detail"] == "Credenziali non valide"

def test_me_without_cookie(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_invalid_token(client):
    client.cookies.set("access_token", "this-is-not-a-valid-token")
    assert client.get("/api/auth/me").status_code == 401


def test_logout(client):
    register(client)

    r = client.post("/api/auth/logout")

    assert r.status_code == 204
    assert client.get("/api/auth/me").status_code == 401