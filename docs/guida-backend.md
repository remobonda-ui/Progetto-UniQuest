# Guida al backend

Questa guida per lavorare sul backend. Spiega come è organizzato quello di UniQuest, come funziona una richiesta e come aggiungere qualcosa di nuovo passo passo.

Per la documentazione completa del progetto (regole di gioco, tabelle DB, tutti gli endpoint e frontend) vedi [documentazione.md](documentazione.md). Se non hai ancora avviato il progetto, parti dal [README](../README.md).

---

## 1. Gli strumenti che usiamo

| Strumento | A cosa serve |
|---|---|
| **Python 3.12** | il linguaggio di programmazione |
| **FastAPI** | la libreria che riceve le richieste e chiama la funzione giusta |
| **Pydantic** | controlla che i dati ricevuti siano corretti (es. e-mail valida) |
| **SQLAlchemy 2** | permette di usare il database con oggetti Python invece di scrivere SQL a mano |
| **PostgreSQL 16** | il database |
| **pytest** | esegue i test automatici |

---

## 2. Mappa dei file

```text
backend/
  app/
    main.py                punto di partenza: crea l'app, collega i router, gestisce gli errori 422
    config.py              impostazioni e parametri di gioco (letti dal file .env)
    database.py            connessione al database, seed e ricerca catalogo esami
    models.py              le tabelle del database
    schemas.py             la forma dei dati che entrano ed escono dalle API
    security.py            password, token JWT, cookie
    game_rules.py          calcolo HP, danni, streak, badge e medie
    routers/
      auth.py              registrazione, login, logout, utente corrente
      exams.py             gestione esami e medie voti
      profile.py           profilo, impostazioni, badge, eliminazione account
      sessions.py          avvio, stato, chiusura e storico sessioni di studio
      stats.py             statistiche di studio aggregate per esame
      stored_exams.py      catalogo esami predefiniti
  tests/
    conftest.py            preparazione comune ai test su PostgreSQL
    test_auth.py           test di registrazione, login, logout e validazioni
    test_exams.py          test sugli esami, HP, voto/lode e medie
    test_game_rules.py     test sulle regole di gioco pure
    test_profile.py        test su profilo, impostazioni, badge ed eliminazione account
    test_sessions.py       test sulle sessioni, vincoli DB, streak e badge tempo
    test_stats.py          test sulle statistiche (usa SQLite in memoria)
    test_stored_exams.py   test sul catalogo esami
  requirements.txt         librerie Python
```

- **`models.py`** descrive come sono fatti i dati **dentro il database**.
- **`schemas.py`** descrive come sono fatti i dati **che arrivano o partono dalle API**.

---

## 3. Come funziona una richiesta: il login

Vediamo cosa succede quando un utente fa il login.

**1. Il frontend manda la richiesta**

```text
POST /api/auth/login
{"email": "mario@example.com", "password": "password!"}
```

**2. FastAPI trova la funzione giusta** in `routers/auth.py`:

```python
@router.post("/login", response_model=UserOut)
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
```

- `@router.post("/login")` collega la funzione all'indirizzo. Il router ha già il prefisso `/api/auth`, quindi l'indirizzo completo è `/api/auth/login`.
- `data: LoginIn` dice: i dati ricevuti devono avere la forma di `LoginIn` (in `schemas.py`). Se l'e-mail non è valida, FastAPI risponde da solo con errore `422` (formattato in italiano da `validation_error_handler` in `main.py`) e la funzione non viene neanche chiamata.
- `db: Session = Depends(get_db)` chiede a FastAPI una connessione al database. `Depends` significa "prima di chiamare la funzione, prepara questa cosa".
- `response_model=UserOut` dice: la risposta va trasformata in `UserOut`, quindi solo `id`, `username` ed `email`.

**3. La funzione fa il suo lavoro**

```python
    email = data.email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenziali non valide")
```

- cerca nel database l'utente con quell'e-mail;
- se non esiste, o la password è sbagliata, risponde con errore `401`. `raise HTTPException(...)` è il modo per rispondere con un errore.

**4. Salva il login in un cookie e risponde**

```python
    set_auth_cookie(response, user.id)
    return user
```

Il **cookie** (`access_token`, `HttpOnly`, `SameSite=Lax`) viene conservato dal browser che lo rimanda automaticamente a ogni richiesta successiva. Così il backend sa chi sei senza chiederti la password ogni volta.

**5. Le richieste successive**

Per gli endpoint che richiedono il login si usa `get_current_user`:

```python
@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
```

`get_current_user` (in `security.py`) legge il cookie, controlla il token JWT e restituisce l'utente. Se non sei loggato o il token non è valido risponde da solo con `401`.

---

## 4. Provare le API dal browser

Con il progetto avviato apri **http://localhost:8000/docs**.

È una pagina generata automaticamente da FastAPI con tutti gli endpoint. Per provarne uno:

1. clicca sull'endpoint (es. `POST /api/auth/register`);
2. clicca **Try it out**;
3. modifica il JSON di esempio;
4. clicca **Execute** e guarda la risposta sotto.

Dopo una registrazione o un login il cookie resta salvato nel browser, quindi puoi provare subito anche `GET /api/auth/me` e gli altri endpoint autenticati.

---

## 5. Aggiungere un nuovo endpoint

Qui sotto trovi i passaggi standard usando come esempio la struttura già presente in `routers/exams.py` (se vuoi un endpoint nuovo su una risorsa diversa, crea un file nuovo in `routers/` con lo stesso schema).

### Passo 1: lo schema (`schemas.py`)

Definisci cosa arriva e cosa restituisci:

```python
class ExamCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    cfu: int = Field(..., ge=1, le=30)


class ExamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    cfu: int
    passed: bool
    grade: int | None = None
    honors: bool = False
    monster_state: MonsterStateSchema
```

- `Field(..., ge=1, le=30)` significa "obbligatorio, maggiore o uguale a 1 e minore o uguale a 30".
- `int | None` significa "un numero oppure vuoto".
- `from_attributes=True` permette di trasformare un oggetto SQLAlchemy in questo schema.

### Passo 2: il router (`routers/<risorsa>.py`)

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user

router = APIRouter(prefix="/api/esempio", tags=["Esempio"])


@router.get("")
def list_items(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ...
```

Aggiungere `user: User = Depends(get_current_user)` richiede automaticamente che l'utente abbia effettuato il login.

Le operazioni sul database più comuni:

| Codice | Cosa fa |
|---|---|
| `db.scalar(select(X).where(...))` | trova **un** elemento (o `None` se non c'è) |
| `db.scalars(select(X).where(...)).all()` | trova **una lista** di elementi |
| `db.get(X, id)` | trova un elemento dal suo `id` |
| `db.add(oggetto)` | prepara il salvataggio di un elemento nuovo |
| `db.delete(oggetto)` | prepara la cancellazione |
| `db.commit()` | **salva davvero** le modifiche. Senza questo non viene salvato niente |
| `db.rollback()` | annulla la transazione corrente in caso di errore (es. `IntegrityError`) |

> **Importante:** filtra sempre per `user.id`, così ogni utente vede e modifica solo i suoi dati. Per gli endpoint che modificano o leggono una risorsa per `id`, controlla sempre che esista e appartenga a `user.id`; altrimenti restituisci `404`.

### Passo 3: collega il router (`main.py`)

Se hai creato un file router nuovo, importalo in `main.py` e registralo con `app.include_router(...)`:

```python
from app.routers import auth, exams, profile, stored_exams, sessions, stats, esempio
```

```python
app.include_router(esempio.router)
```

### Passo 4: prova da http://localhost:8000/docs

Fai prima il login (o la registrazione), poi prova i nuovi endpoint.

### Passo 5: scrivi i test (`tests/test_<risorsa>.py`)

```python
def test_create_exam(client):
    client.post(
        "/api/auth/register",
        json={"username": "Mario", "email": "mario@example.com", "password": "password!"},
    )

    r = client.post("/api/exams", json={"name": "Analisi 1", "cfu": 9})

    assert r.status_code == 201
    assert r.json()["name"] == "Analisi 1"


def test_list_exams_requires_login(client):
    assert client.get("/api/exams").status_code == 401
```

Poi esegui:

```powershell
docker compose exec backend pytest -v
```

---

## 6. Modificare il database

Le tabelle sono descritte in `models.py`. Ogni classe è una tabella e ogni `mapped_column` è una colonna:

```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
```

- `primary_key=True`: identificativo unico della riga;
- `unique=True`: due righe non possono avere lo stesso valore;
- `nullable=False`: il valore è obbligatorio;
- `ForeignKey("users.id", ondelete="CASCADE")`: collega la riga a un utente e la cancella in automatico se l'utente viene eliminato;
- `CheckConstraint(...)`: impone un controllo direttamente nel database;
- `Index(..., unique=True, postgresql_where=..., sqlite_where=...)`: indice unico parziale (usato per garantire una sola sessione attiva per utente sia su PostgreSQL sia su SQLite).

**Quando il backend parte, crea in automatico le tabelle che non esistono.** Ma **non modifica le tabelle già esistenti**. Quindi se aggiungi o cambi colonne, vincoli o indici su una tabella esistente, devi applicare la modifica SQL manualmente oppure ricreare il database di sviluppo:

```powershell
docker compose down -v
docker compose up -d
```

> **Attenzione:** `docker compose down -v` cancella tutti i dati del database.

---

## 7. I test

I test sono funzioni che chiamano il backend come farebbe il frontend e controllano che le risposte siano corrette. Servono a capire subito se una modifica ha rotto qualcosa.

- Quasi tutti i test usano un **database PostgreSQL separato** (`<POSTGRES_DB>_test`), quindi non toccano i dati reali. `test_stats.py` usa invece un database SQLite in memoria.
- Prima di ogni test il database di test viene svuotato e ricreato: ogni test parte da zero.
- Ogni test è una funzione che inizia con `test_` dentro un file `test_*.py`.
- `client` è un finto browser (`client.post(...)`, `client.get(...)`, ecc.).
- `assert` verifica la condizione; se non è vera, il test fallisce.

Comandi utili:

| Comando | Cosa fa |
|---|---|
| `docker compose exec backend pytest` | esegue tutti i test |
| `docker compose exec backend pytest -v` | mostra una riga per ogni test |
| `docker compose exec backend pytest -x` | si ferma al primo test che fallisce |
| `docker compose exec backend pytest -k login` | esegue solo i test con "login" nel nome |

Scrivi almeno un test per ogni endpoint nuovo: uno per il caso che funziona e uno per un caso di errore.
