# UniQuest

Backend: Python + FastAPI · Database: PostgreSQL · Frontend: Vue 3 + Vite · Docker Compose

---

## Com'è fatto il progetto

Il progetto è diviso in tre parti, e ognuna gira in un suo Docker container:

- **Frontend**: `frontend/`
- **Backend**: `backend/`
- **Database**: PostgreSQL, gestito da Docker

C'è anche **Adminer**, un piccolo sito per guardare dentro il database.

```
backend/
  app/            codice del backend
  tests/          test automatici del backend
  requirements.txt  librerie Python usate
frontend/
  src/            codice del sito
docs/             documentazione
docker-compose.yml
.env              impostazioni segrete (password ecc.)
```

---

## Primo avvio

**1. Scarica il progetto**

```powershell
git clone <indirizzo-del-repository>
```
```powershell
cd Uniquest
```

**2. Crea il file `.env`**

Il file `.env` contiene password e chiavi segrete, quindi non è su Git: ognuno crea il suo. Copia il file di esempio:

```powershell
copy .env.example .env
```

Poi apri `.env` e cambia almeno `POSTGRES_PASSWORD` e `SECRET_KEY`.

**3. Avvia tutto**

```powershell
docker compose up -d --build
```

Quando ha finito, apri:

| Indirizzo | Cosa trovi |
|---|---|
| http://localhost:5173 | Il sito (frontend) |
| http://localhost:8000/docs | Le API del backend: puoi provarle direttamente dal browser |
| http://localhost:8080 | Adminer, per guardare il database |

Per entrare in Adminer: Sistema `PostgreSQL`, Server `db`, e utente, password e database scritti nel tuo `.env`.

---

## Comandi di tutti i giorni

Tutti i comandi vanno eseguiti dalla cartella principale del progetto (`Uniquest`), con Docker Desktop aperto.

| Cosa vuoi fare | Comando |
|---|---|
| Avviare il progetto | `docker compose up -d` |
| Fermare il progetto | `docker compose down` |
| Eseguire i test del backend | `docker compose exec backend pytest -v` |
| Creare la build del frontend | `docker compose exec frontend npm run build` |
| Hai aggiunto una libreria (`requirements.txt` o `package.json`) | `docker compose up -d --build -V` |
| Cancellare il database e ripartire da zero | `docker compose down -v` e poi `docker compose up -d` |

> **Attenzione:** `docker compose down -v` cancella **tutti i dati** del database. Usalo solo quando serve davvero e in development.

**Non serve riavviare quando modifichi il codice:** backend e frontend si aggiornano da soli quando salvi un file.

---

## Documentazione

- [docs/documentazione.md](docs/documentazione.md): documentazione completa del progetto (architettura, regole di gioco, database, API, sicurezza, frontend, configurazione e test).
- [docs/guida-backend.md](docs/guida-backend.md): guida introduttiva al backend per chi lavora sul progetto.