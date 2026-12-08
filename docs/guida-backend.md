# Guida al backend

Questa guida è per chi non ha mai lavorato su un backend. Spiega come è organizzato il nostro, come funziona, e come aggiungere qualcosa di nuovo passo passo.

Se non hai ancora avviato il progetto, parti dal [README](../README.md).

---

## 1. Gli strumenti che usiamo

| Strumento | A cosa serve |
|---|---|
| **Python** | il linguaggio di programmazione |
| **FastAPI** | la libreria che riceve le richieste e chiama la funzione giusta |
| **Pydantic** | controlla che i dati ricevuti siano corretti (es. e-mail valida) |
| **SQLAlchemy** | permette di usare il database con oggetti Python invece di scrivere SQL a mano |
| **PostgreSQL** | il database |
| **pytest** | esegue i test automatici |

---

## 3. Mappa dei file

```
backend/
  app/
    main.py        punto di partenza: crea l'app e collega i router
    config.py      impostazioni (letti dal file .env)
    database.py    connessione al database
    models.py      le TABELLE del database
    schemas.py     la FORMA dei dati che entrano ed escono dalle API
    security.py    password, login, cookie
    routers/
      auth.py      gli endpoint di registrazione, login, logout
  tests/
    conftest.py    preparazione comune a tutti i test
    test_auth.py   i test del login
  requirements.txt le librerie Python necessarie
```

- **`models.py`** descrive come sono fatti i dati **dentro il database**.
- **`schemas.py`** descrive come sono fatti i dati **che arrivano o partono dalle API**.

---

## 4. Richiesta: il login

Vediamo cosa succede quando un utente fa il login.

**1. Il frontend manda la richiesta**

```
POST /api/auth/login
{"email": "mario@example.com", "password": "password!"}
```

**2. FastAPI trova la funzione giusta** in `routers/auth.py`:

```python
@router.post("/login", response_model=UserOut)
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
```

- `@router.post("/login")` collega la funzione all'indirizzo. Il router ha già il prefisso `/api/auth`, quindi l'indirizzo completo è `/api/auth/login`.
- `data: LoginIn` dice: i dati ricevuti devono avere la forma di `LoginIn` (in `schemas.py`). Se l'e-mail non è valida, FastAPI risponde da solo con errore `422` e la funzione non viene neanche chiamata.
- `db: Session = Depends(get_db)` chiede a FastAPI di darci una connessione al database. `Depends` significa "prima di chiamare la funzione, prepara questa cosa".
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

Il **cookie** viene conservato automaticamente dal browser che lo rimanda in automatico a ogni richiesta successiva. Così il backend sa chi sei senza chiederti la password ogni volta.

**5. Le richieste successive**

Per gli endpoint che richiedono il login si usa `get_current_user`:

```python
@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
```

`get_current_user` (in `security.py`) legge il cookie, controlla che sia valido e restituisce l'utente. Se non sei loggato risponde da solo con `401`.

---

## 5. Provare le API dal browser

Con il progetto avviato apri **http://localhost:8000/docs**.

È una pagina generata automaticamente da FastAPI con tutti gli endpoint. Per provarne uno:

1. clicca sull'endpoint (es. `POST /api/auth/register`);
2. clicca **Try it out**;
3. modifica il JSON di esempio;
4. clicca **Execute** e guarda la risposta sotto.

Dopo una registrazione o un login il cookie resta salvato nel browser, quindi puoi provare subito anche `GET /api/auth/me`.

---

## 6. Aggiungere un nuovo endpoint

Come esempio aggiungiamo due endpoint per gli esami:

- `GET /api/exams`: la lista degli esami dell'utente loggato;
- `POST /api/exams`: aggiunge un esame.

### Passo 1: lo schema (`schemas.py`)

Definisci cosa arriva (`ExamIn`) e cosa restituisci (`ExamOut`):

```python
class ExamIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    cfu: int = Field(ge=1, le=30)


class ExamOut(BaseModel):
    id: int
    name: str
    cfu: int
    passed: bool
    grade: int | None

    model_config = {"from_attributes": True}
```

- `Field(ge=1, le=30)` significa "maggiore o uguale a 1 e minore o uguale a 30".
- `int | None` significa "un numero oppure vuoto".
- `from_attributes` serve per poter trasformare un oggetto del database in questo schema.

### Passo 2: il router (`routers/exams.py`, file nuovo)
Se non esiste creiamo il router apposito per gli esami.

```python
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, User
from app.schemas import ExamIn, ExamOut
from app.security import get_current_user

router = APIRouter(prefix="/api/exams", tags=["Exams"])


@router.get("", response_model=list[ExamOut])
def list_exams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ...


@router.post("", response_model=ExamOut, status_code=201)
def create_exam(data: ExamIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ...
```
Aggiungere `user: User = Depends(get_current_user)` significa dire automaticamente che bisogna aver fatto il login(e quindi bisogna avere un utente) prima di usare questo endpoint.

Le operazioni sul database più comuni:

| Codice | Cosa fa |
|---|---|
| `db.scalar(select(X).where(...))` | trova **un** elemento (o `None` se non c'è) |
| `db.scalars(select(X).where(...)).all()` | trova **una lista** di elementi |
| `db.get(X, id)` | trova un elemento dal suo `id` |
| `db.add(oggetto)` | prepara il salvataggio di un elemento nuovo |
| `db.delete(oggetto)` | prepara la cancellazione |
| `db.commit()` | **salva davvero** le modifiche. Senza questo non viene salvato niente! |

> **Importante:** filtra sempre per `user.id`, così ogni utente vede e modifica solo i suoi dati.
Inoltre, controllare sempre che l'utente loggato possa accedere a quello che sta richiedendo.
Es. in un endpoint per la modifica di un esame specifico, la prima cosa da fare è controllare se quell'esame esiste, e poi controllare se l'utente di quell'esame è lo stesso che sta provando a modificarlo(`user`), altrimenti si restituisce un error e non si procede nel modificare.

### Passo 3: collega il router (`main.py`)
Senza questo non verrà mai creato il nuovo router.

```python
from app.routers import auth, exams
```

e sotto `app.include_router(auth.router)`:

```python
app.include_router(exams.router)
```

### Passo 4: prova da http://localhost:8000/docs

Fai prima il login (o la registrazione), poi prova i nuovi endpoint.

### Passo 5: scrivi i test (`tests/test_exams.py`, file nuovo)

```python
def login(client):
    client.post(
        "/api/auth/register",
        json={"username": "Mario", "email": "mario@example.com", "password": "password!"},
    )


def test_create_exam(client):
    login(client)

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

## 7. Modificare il database

Le tabelle sono descritte in `models.py`. Ogni classe è una tabella e ogni `mapped_column` è una colonna:

```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
```

- `primary_key=True`: è l'identificativo unico della riga;
- `unique=True`: due righe non possono avere lo stesso valore;
- `nullable=False`: il valore è obbligatorio;
- `ForeignKey("users.id")`: questa colonna punta a un utente (es. l'esame appartiene a un utente).

**Quando il backend parte, crea in automatico le tabelle che non esistono.** Ma **non modifica le tabelle che esistono già**. Quindi se aggiungi o cambi una colonna in una tabella esistente, devi ricreare il database:

```powershell
docker compose down -v
```
```powershell
docker compose up -d
```

> **Attenzione:** questo cancella tutti i dati del database.

---

## 8. I test

I test sono piccole funzioni che usano il backend come farebbe il frontend e controllano che la risposta sia giusta. Servono a scoprire subito se una modifica ha rotto qualcosa.

- I test usano un **database separato** (`uniquest_test`, nello stesso PostgreSQL), quindi non toccano i dati reali.
- Prima di ogni test il database di test viene svuotato: ogni test parte da zero.
- Un test è una funzione che inizia con `test_` dentro un file che inizia con `test_`.
- `client` è un finto browser: `client.post(...)`, `client.get(...)` fanno le richieste.
- `assert` controlla che una cosa sia vera. Se non lo è, il test fallisce.

Comandi utili:

| Comando | Cosa fa |
|---|---|
| `docker compose exec backend pytest` | esegue tutti i test |
| `docker compose exec backend pytest -v` | mostra una riga per ogni test |
| `docker compose exec backend pytest -x` | si ferma al primo test che fallisce |
| `docker compose exec backend pytest -k login` | esegue solo i test con "login" nel nome |

Scrivi almeno un test per ogni endpoint nuovo: uno per il caso che funziona e uno per un caso di errore.