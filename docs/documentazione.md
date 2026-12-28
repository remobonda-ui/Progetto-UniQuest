# Documentazione UniQuest

UniQuest è un'applicazione web per tracciare gli esami universitari e lo studio individuale usando meccaniche ispirate ai giochi di ruolo: ogni esame corrisponde a un mostro con punti vita (HP) proporzionali ai CFU, e ogni sessione di studio completata riduce gli HP del mostro.

Progetto universitario realizzato da Antelmi Giulio, Bondanese Remo e Lacorte Yonis.

Per le istruzioni rapide di avvio locale è presente il [README](../README.md). Per chi inizia a lavorare sul backend esiste anche [guida-backend.md](guida-backend.md).

## Indice

1. [Panoramica e architettura](#1-panoramica-e-architettura)
2. [Regole di gioco](#2-regole-di-gioco)
3. [Database](#3-database)
4. [API backend](#4-api-backend)
5. [Autenticazione e sicurezza](#5-autenticazione-e-sicurezza)
6. [Frontend](#6-frontend)
7. [Configurazione](#7-configurazione)
8. [Avvio, comandi e test](#8-avvio-comandi-e-test)

---

## 1. Panoramica e architettura

L'applicazione è divisa in tre servizi eseguiti tramite Docker Compose (più Adminer come interfaccia grafica per il database in locale, da disabilitare in produzione).

| Componente | Tecnologie principali | Cartella |
|---|---|---|
| Frontend | Vue 3, Vite, Vue Router, Pinia, Tailwind CSS 4 | `frontend/` |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2 | `backend/` |
| Database | PostgreSQL 16 | container `db` |
| Strumento DB (locale) | Adminer | container `adminer` |

In sviluppo il frontend gira su `http://localhost:5173` e inoltra le richieste verso `/api` al backend su `http://localhost:8000`. Il backend si connette a PostgreSQL tramite SQLAlchemy ed espone solo API REST in JSON. L'autenticazione avviene tramite cookie `HttpOnly` gestito dal browser.

### Struttura delle cartelle

```text
Uniquest/
  backend/
    app/
      routers/
        auth.py            registrazione, login, logout, utente corrente
        exams.py           gestione esami e medie voti
        profile.py         profilo, impostazioni, badge, eliminazione account
        sessions.py        avvio, stato, chiusura e storico sessioni
        stats.py           minuti totali e per esame
        stored_exams.py    catalogo esami predefiniti
      config.py            variabili d'ambiente e parametri di gioco
      database.py          connessione DB, seed e ricerca catalogo
      game_rules.py        calcolo HP, danni, streak, badge e medie
      main.py              creazione app FastAPI, CORS, gestione errori 422
      models.py            tabelle SQLAlchemy
      schemas.py           schemi Pydantic di richiesta e risposta
      security.py          hash password, token JWT e cookie
    tests/                 test automatici con pytest
    Dockerfile
    requirements.txt
  frontend/
    src/
      api/                 wrapper fetch verso gli endpoint /api
      assets/monsters/     sprite PNG dei mostri (e sottocartella sconfitti/)
      components/          ExamCard, ExamMenu, MonsterSprite, PassExamForm, CelebrationOverlay
      game/                configurazione, regole di visualizzazione, audio, celebrazioni
      stores/              store Pinia (auth e session)
      views/               pagine dell'applicazione
      App.vue              layout generale, header, barra timer globale, footer
      main.js              avvio app Vue
      router.js            definizione rotte e guardie di accesso
      style.css            tema colori, font e animazioni CSS
    Dockerfile
    package.json
  docs/                    documentazione
  docker-compose.yml
  .env.example
  README.md
```

---

## 2. Regole di gioco

La logica di dominio lato backend si trova in `backend/app/game_rules.py`. I parametri numerici hanno valori predefiniti modificabili da variabili d'ambiente.

### Mostri e HP

- Ogni esame non superato ha un mostro associato.
- Gli HP massimi si calcolano come `cfu * HP_PER_CFU` (con `HP_PER_CFU = 10` di default e `cfu` compreso tra 1 e 30).
- Il danno dipende dai minuti di studio delle sole sessioni con stato `completata` e dall'impostazione personale dell'utente `minutes_per_hp` (tra 10 e 60, default 60): `danno = minuti_totali // minutes_per_hp`.
- Cambiare `minutes_per_hp` nel profilo ricalcola immediatamente gli HP rimanenti di tutti gli esami usando anche i minuti già studiati in passato.
- Stati possibili del mostro:
  - `sconfitto`: l'esame è stato segnato come superato (`current_hp = 0`).
  - `indebolito`: l'esame non è ancora superato ma i danni hanno portato gli HP rimanenti a 1 o meno (`current_hp = 1`).
  - `vivo`: l'esame non è superato e `current_hp > 1`.

Quindi lo studio porta il mostro fino a 1 HP; per sconfiggerlo definitivamente bisogna segnare l'esame come superato inserendo il voto.

### Sessioni di studio

- Le sessioni funzionano come un timer studio + pausa.
- All'avvio l'utente sceglie e invia al server:
  - `planned_study_minutes`: intero tra 15 e 60 (dal frontend a passi di 5, default 25).
  - `planned_break_minutes`: intero tra 5 e 30 (dal frontend a passi di 5, default 5).
- Un utente può avere al massimo una sessione attiva (`status = 'attiva'`) alla volta. Il vincolo è applicato sia nell'API sia con un indice unico nel database.
- Non è possibile avviare una sessione su un esame già superato o appartenente a un altro utente.
- Alla chiusura, il backend verifica che:
  - `study_minutes` non superi `planned_study_minutes`;
  - `break_minutes` non superi `planned_break_minutes`;
  - non siano registrati minuti di pausa (`break_minutes > 0`) se non sono stati completati tutti i minuti di studio previsti;
  - `study_minutes + break_minutes` non superi il tempo realmente trascorso da `started_at` più la tolleranza (`SESSION_MINUTES_TOLERANCE`, default 2 minuti).
- Se `study_minutes >= MIN_STUDY_MINUTES` (default 15), la sessione passa a `completata`; altrimenti passa a `interrotta` e non assegna danni, streak né badge.

### Streak

- La streak viene aggiornata solo alla chiusura di una sessione `completata`, usando il fuso orario `Europe/Rome`.
- Confrontando la data dell'ultima sessione completata (`last_study_at`) con la data odierna:
  - nessuna sessione precedente: la streak diventa 1;
  - stesso giorno: la streak resta invariata;
  - giorno successivo: la streak aumenta di 1;
  - oltre un giorno di pausa: la streak riparte da 1.
- `best_streak` conserva il valore massimo raggiunto.

### Badge

I badge definiti in `backend/app/config.py` sono:

| Codice | Nome | Descrizione | Condizione |
|---|---|---|---|
| `Primo_sangue` | Primo sangue | Hai sconfitto il tuo primo esame. Aura. | Segnare un esame come superato |
| `streak_corta` | Secchioncino | Hai raggiunto una streak di 7 giorni. Sei un grande. | `current_streak >= 7` (`STREAK_SHORT_BADGE_DAYS`) |
| `streak_lunga` | Secchione | Streak di 30?! Wow, sei un mostro. | `current_streak >= 30` (`STREAK_LONG_BADGE_DAYS`) |
| `dieci_ore` | Studio matto e disperato | Hai studiato in totale per 10 ore. Crazy. | Almeno 600 minuti in sessioni completate (`TEN_HOURS_BADGE_MINUTES`) |

Ogni badge può essere sbloccato una sola volta per utente (vincolo unico su `(user_id, code)`).

### Medie e libretto

L'endpoint `GET /api/exams/medie` considera gli esami con `passed = true`, voto presente e `cfu > 0`, e restituisce:

- media aritmetica (arrotondata a 2 decimali);
- media ponderata sui CFU (arrotondata a 2 decimali);
- numero di esami superati;
- CFU totali ottenuti;
- numero di lodi.

Se non ci sono esami superati, entrambe le medie sono `null`.

### Scelta degli sprite

Gli sprite dei mostri non sono salvati nel database. In `frontend/src/components/ExamCard.vue` è presente una lista di 39 file PNG (con relativa versione sconfitta in `frontend/src/assets/monsters/sconfitti/`). Una funzione hash sull'`id` dell'esame seleziona sempre lo stesso sprite in modo deterministico. Il componente `MonsterSprite.vue` supporta anche la ricezione di eventuali campi opzionali `sprite` e `palette` per ricolorare i pixel su `<canvas>`, opzione però non più implementata, ma mantenuta in caso di un futuro aggiornamento.

---

## 3. Database

Lo schema è definito in `backend/app/models.py` con SQLAlchemy. All'avvio del backend vengono create automaticamente le tabelle mancanti tramite `Base.metadata.create_all`. In caso di modifiche a tabelle già esistenti in locale è necessario applicare le modifiche SQL a mano oppure ricreare il volume del database.

### Enum `session_status`

Valori ammessi: `attiva`, `completata`, `interrotta`.

### Tabelle

#### `users`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | intero | chiave primaria, autoincrement |
| `username` | varchar(50) | `UNIQUE`, `NOT NULL` |
| `email` | varchar(100) | `UNIQUE`, `NOT NULL` |
| `password_hash` | varchar(255) | `NOT NULL` |
| `last_study_at` | timestamp con fuso | nullable |
| `minutes_per_hp` | intero | `NOT NULL`, default 60, check tra `MIN_MINUTES_PER_HP` e `MAX_MINUTES_PER_HP` |
| `current_streak` | intero | `NOT NULL`, default 0 |
| `best_streak` | intero | `NOT NULL`, default 0 |
| `created_at` | timestamp con fuso | default `now()` |

#### `exams`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | intero | chiave primaria, autoincrement |
| `user_id` | intero | FK verso `users.id` (`ON DELETE CASCADE`), `NOT NULL` |
| `name` | varchar(100) | `NOT NULL` |
| `cfu` | intero | `NOT NULL`, check `BETWEEN 1 AND 30` |
| `passed` | booleano | `NOT NULL`, default `false` |
| `grade` | intero | nullable, check `NULL` oppure `BETWEEN 18 AND 30` |
| `honors` | booleano | `NOT NULL`, default `false`, check `NOT honors OR grade = 30` |
| `passed_at` | timestamp con fuso | nullable |
| `created_at` | timestamp con fuso | default `now()` |

#### `study_sessions`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | intero | chiave primaria, autoincrement |
| `user_id` | intero | FK verso `users.id` (`ON DELETE CASCADE`), `NOT NULL` |
| `exam_id` | intero | FK verso `exams.id` (`ON DELETE CASCADE`), `NOT NULL` |
| `started_at` | timestamp con fuso | default `now()` |
| `ended_at` | timestamp con fuso | nullable |
| `planned_study_minutes` | intero | `NOT NULL`, default 25, check tra `MIN_STUDY_MINUTES` e `MAX_STUDY_MINUTES` |
| `planned_break_minutes` | intero | `NOT NULL`, default 5, check tra `MIN_BREAK_MINUTES` e `MAX_BREAK_MINUTES` |
| `study_minutes` | intero | `NOT NULL`, default 0, check `>= 0` |
| `break_minutes` | intero | `NOT NULL`, default 0, check `>= 0` |
| `status` | `session_status` | default `attiva` |

Indice unico: `uq_study_sessions_active_user` su `(user_id)` con condizione `status = 'attiva'`.

#### `user_badges`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | intero | chiave primaria, autoincrement |
| `user_id` | intero | FK verso `users.id` (`ON DELETE CASCADE`), `NOT NULL` |
| `code` | varchar(50) | `NOT NULL` |
| `earned_at` | timestamp con fuso | default `now()` |

Vincolo unico `uq_user_badges_user_code` su `(user_id, code)`.

#### `stored_exams`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | intero | chiave primaria, autoincrement |
| `name` | varchar(100) | `NOT NULL` |
| `cfu` | intero | `NOT NULL` |

Se la tabella è vuota all'avvio, viene popolata con 6 esami di esempio definiti in `DEFAULT_STORED_EXAMS` (`models.py`): Analisi Matematica (12), Fisica Generale (12), Algoritmi e Strutture Dati (6), Basi di Dati (6), Sistemi Operativi (12), Ingegneria del Software (12).

---

## 4. API backend

Tutte le API rispondono in JSON. La documentazione interattiva generata da FastAPI è disponibile su `http://localhost:8000/docs`.

### Formato degli errori

- Per errori di validazione (`422`), `main.py` restituisce messaggi tradotti in italiano con questa forma:

```json
{
  "detail": "Dati non validi",
  "errors": {
    "campo": "messaggio di errore"
  }
}
```

- Altri codici di stato usati: `400`, `401` (non autenticato o credenziali errate), `404` (risorsa assente o di un altro utente), `409` (conflitto).

### Health check

| Metodo | Percorso | Auth | Descrizione |
|---|---|---|---|
| `GET` | `/api/health` | No | Restituisce `{"status": "ok"}` |

### Autenticazione (`/api/auth`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `POST` | `/api/auth/register` | No | `201` | Registra un nuovo utente (`username`, `email`, `password`) e imposta il cookie |
| `POST` | `/api/auth/login` | No | `200` | Verifica credenziali (`email`, `password`) e imposta il cookie |
| `POST` | `/api/auth/logout` | No | `204` | Cancella il cookie di autenticazione |
| `GET` | `/api/auth/me` | Si | `200` | Restituisce `id`, `username` ed `email` dell'utente autenticato |

Regole di registrazione:
- `email` viene salvata e cercata in minuscolo.
- `username` viene privato di spazi iniziali/finali, non può essere vuoto ed è univoco in modo case-insensitive.
- `password` deve essere lunga almeno 8 caratteri e contenere almeno un carattere che non sia lettera, numero o spazio.

### Esami (`/api/exams`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `GET` | `/api/exams` | Si | `200` | Elenco esami dell'utente con `monster_state` calcolato |
| `POST` | `/api/exams` | Si | `201` | Crea un nuovo esame (`name`, `cfu`) |
| `GET` | `/api/exams/medie` | Si | `200` | Medie voti, esami superati, CFU ottenuti e lodi |
| `GET` | `/api/exams/{exam_id}` | Si | `200` | Dettaglio di un esame dell'utente |
| `PATCH` | `/api/exams/{exam_id}` | Si | `200` | Aggiorna nome, CFU o esito (`passed`, `grade`, `honors`) e restituisce anche `newly_unlocked_badges` |
| `DELETE` | `/api/exams/{exam_id}` | Si | `204` | Elimina l'esame e le relative sessioni |

Vincoli su `PATCH /api/exams/{exam_id}`:
- `passed = true` richiede un voto tra 18 e 30.
- `passed = false` azzera `grade`, `honors` e `passed_at`.
- `honors = true` è consentito solo con `grade = 30`.

### Sessioni di studio (`/api/sessions`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `GET` | `/api/sessions` | Si | `200` | Tutte le sessioni dell'utente, dalla più recente |
| `GET` | `/api/sessions/active` | Si | `200` | Sessione attiva corrente (`404` se assente) |
| `GET` | `/api/sessions/{exam_id}` | Si | `200` | Sessioni dell'utente per un esame specifico |
| `POST` | `/api/sessions/start` | Si | `201` | Avvia una sessione (`exam_id`, `planned_study_minutes`, `planned_break_minutes`) |
| `POST` | `/api/sessions/end` | Si | `200` | Chiude la sessione attiva (`study_minutes`, `break_minutes`) e aggiorna esame, streak e badge |

Flusso tipico di una sessione:

1. `POST /api/sessions/start` crea la riga con `status = 'attiva'`, `started_at` generato dal database e i minuti pianificati salvati.
2. Durante la navigazione il frontend interroga `GET /api/sessions/active` per riallineare la sessione attiva.
3. `POST /api/sessions/end` valida i minuti inviati, aggiorna `ended_at` e `status`, ricalcola streak e badge (se completata) e restituisce `StudySessionLogResult`.

### Profilo (`/api/profile`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `GET` | `/api/profile` | Si | `200` | Profilo completo con streak, esami e codici badge sbloccati |
| `PATCH` | `/api/profile/settings` | Si | `200` | Aggiorna `minutes_per_hp` e restituisce il profilo aggiornato |
| `GET` | `/api/profile/badges` | Si | `200` | Tutti i badge con stato `unlocked` e data `earned_at` |
| `DELETE` | `/api/profile` | Si | `204` | Elimina account, esami, sessioni e badge e rimuove il cookie |

### Statistiche (`/api/stats`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `GET` | `/api/stats` | Si | `200` | Minuti totali e suddivisione per esame (solo sessioni `completata`) |

L'aggregazione avviene direttamente in SQL tramite `SUM` e `GROUP BY`.

### Catalogo esami (`/api/stored-exams`)

| Metodo | Percorso | Auth | Stato | Descrizione |
|---|---|---|---|---|
| `GET` | `/api/stored-exams` | No | `200` | Elenco dei suggerimenti esami; accetta il parametro opzionale `search` (1-100 caratteri, case-insensitive) |

---

## 5. Autenticazione e sicurezza

- Le password sono salvate come hash Argon2 tramite `pwdlib`. Non vengono mai restituite dalle API né mostrate negli errori.
- Il login genera un token JWT firmato con algoritmo `HS256` e scadenza a 30 giorni, salvato nel cookie `access_token` con attributi `HttpOnly` e `SameSite=Lax`.
- L'attributo `Secure` del cookie è disattivato solo quando `DEV=true` e attivo in tutti gli altri casi.
- All'avvio il backend rifiuta di partire se `SECRET_KEY` non è impostata.
- Tutti gli endpoint autenticati passano dalla dipendenza `get_current_user` e filtrano le query per `user.id`. Richiedere un esame appartenente a un altro utente restituisce `404`.
- L'avvio della sessione gestisce le richieste concorrenti intercettando `IntegrityError` sull'indice unico parziale (`409`). La chiusura usa `SELECT ... FOR UPDATE` per serializzare chiamate simultanee alla stessa sessione.
- La cancellazione dell'account (`DELETE /api/profile`) è immediata: rimuove la riga in `users` e a cascata tutti i dati collegati, poi cancella il cookie con gli stessi flag usati per impostarlo. Il frontend rimuove inoltre dal `localStorage` le chiavi `uniquest-sessione-*`.

### Limiti noti

- Lo stato di pausa del timer è memorizzato solo nel `localStorage` del browser, non nel database. Aprendo una sessione attiva da un browser diverso, il timer non conosce eventuali pause fatte sul primo dispositivo.

---

## 6. Frontend

Il frontend è una single-page application Vue 3 organizzata con Pinia per lo stato e Vue Router per la navigazione.

### Rotte

Definite in `frontend/src/router.js`:

| Percorso | Vista | Accesso |
|---|---|---|
| `/` | `HomeView.vue` | solo autenticati |
| `/studio/:id` | `StudyView.vue` | solo autenticati |
| `/profilo` | `ProfileView.vue` | solo autenticati |
| `/statistiche` | `StatsView.vue` | solo autenticati |
| `/login` | `LoginView.vue` | solo ospiti |
| `/registrati` | `RegisterView.vue` | solo ospiti |
| `/privacy` | `PrivacyView.vue` | pubblico |

Qualsiasi altro percorso reindirizza a `/`. Prima della prima navigazione la guardia chiama `auth.fetchMe()` per verificare la validità del cookie.

### Store Pinia

- `stores/auth.js`: mantiene l'utente autenticato (`user`, `checked`, `isLoggedIn`) ed espone `fetchMe`, `login`, `register`, `logout` e `deleteAccount`.
- `stores/session.js`: gestisce l'eventuale sessione di studio attiva a livello globale. Mantiene il conteggio al secondo, le pause salvate in `localStorage`, la sincronizzazione tra tab tramite l'evento `storage`, il titolo della scheda del browser, le notifiche e gli allarmi di fine studio/pausa, e la chiusura automatica quando termina una sessione pianificata.

### Barra della sessione attiva

In `App.vue`, se l'utente è autenticato e ha una sessione attiva, sotto l'header compare una barra cliccabile su tutte le pagine tranne `/studio/<id>` della sessione in corso. Mostra fase corrente (`Studio`, `Pausa`, `Timer fermo`, `In corso da`, `Fine`), nome dell'esame e countdown in tempo reale, coSi da poter consultare statistiche o profilo senza perdere il timer.

Nella home il pulsante sulla card dell'esame attivo riporta `Apri timer` mentre il timer sta andando e `Riprendi` quando è in pausa; gli altri esami mostrano `Vedi` finché c'è già una sessione aperta.

Se l'utente prova a terminare una sessione prima della fine del tempo previsto, `StudyView.vue` apre una finestra di conferma con avviso specifico se non sono stati ancora raggiunti i 15 minuti minimi.

### Animazioni, celebrazioni e audio

- `style.css` definisce le animazioni CSS (`pop-in`, `hit-shake`, `victory-jump`, `monster-bob`, `float-up`, `confetti-fall`, `badge-shine`) e le transizioni della lista esami, tutte attive solo con `prefers-reduced-motion: no-preference`.
- `game/celebrate.js` e `components/CelebrationOverlay.vue` gestiscono i coriandoli pixelati e il popup di ricompensa al superamento di un esame, allo sblocco di un badge o al completamento automatico di una sessione mentre si sta visitando un'altra pagina.
- `game/alarm.js` riproduce piccoli suoni con Web Audio API per pausa, fine sessione, colpo a segno, vittoria e badge, oltre alle notifiche del browser quando la scheda è in background.

### Fuso orario

Tutte le date usate per streak, grafico degli ultimi 7 giorni, storico sessioni e profilo vengono formattate e raggruppate sul fuso `Europe/Rome` (`frontend/src/game/rules.js`), in modo da coincidere con il calcolo lato backend. Per il grafico e lo storico viene usato `ended_at` (con ripiego su `started_at` se `ended_at` è assente).

---

## 7. Configurazione

Le impostazioni del backend vengono lette da variabili d'ambiente in `backend/app/config.py`. Un modello è disponibile in `.env.example`.

| Variabile | Default | Descrizione |
|---|---|---|
| `POSTGRES_USER` | `""` | Utente PostgreSQL |
| `POSTGRES_PASSWORD` | `""` | Password PostgreSQL |
| `POSTGRES_DB` | `""` | Nome del database |
| `DATABASE_URL` | costruito da `POSTGRES_*` su `db:5432` | URL completo SQLAlchemy (opzionale) |
| `SECRET_KEY` | obbligatoria | Chiave usata per firmare i JWT; se manca il backend non si avvia |
| `DEV` | `false` | Se `true`, disattiva il flag `Secure` sul cookie per l'uso in HTTP locale |
| `CORS_ORIGINS` | `http://localhost:5173` | Origini consentite, separate da virgola |
| `HP_PER_CFU` | `10` | HP massimi per singolo CFU |
| `MIN_MINUTES_PER_HP` | `10` | Limite minimo per l'impostazione utente |
| `MAX_MINUTES_PER_HP` | `60` | Limite massimo per l'impostazione utente |
| `MINUTES_PER_HP` | `60` | Valore iniziale per i nuovi utenti |
| `DEFAULT_STUDY_MINUTES` | `25` | Default colonna `planned_study_minutes` |
| `DEFAULT_BREAK_MINUTES` | `5` | Default colonna `planned_break_minutes` |
| `MIN_STUDY_MINUTES` | `15` | Minimo minuti di studio per completare una sessione e avviarla |
| `MAX_STUDY_MINUTES` | `60` | Massimo minuti di studio pianificabili |
| `MIN_BREAK_MINUTES` | `5` | Minimo minuti di pausa pianificabili |
| `MAX_BREAK_MINUTES` | `30` | Massimo minuti di pausa pianificabili |
| `SESSION_MINUTES_TOLERANCE` | `2` | Tolleranza in minuti sul tempo trascorso alla chiusura |
| `STREAK_SHORT_BADGE_DAYS` | `7` | Giorni per il badge `streak_corta` |
| `STREAK_LONG_BADGE_DAYS` | `30` | Giorni per il badge `streak_lunga` |
| `TEN_HOURS_BADGE_MINUTES` | `600` | Minuti totali per il badge `dieci_ore` |

Nota: in `frontend/src/game/config.js` i limiti dei selettori (`STUDIO`, `PAUSA`, `MINUTI_PER_HP`) sono definiti staticamente (rispettivamente 15-60 passo 5, 5-30 passo 5 e 10-60 passo 5). Se si cambiano i corrispondenti valori nel backend, conviene aggiornare anche questo file. Nel selettore di `ProfileView.vue` eventuali valori non multipli di 5 già salvati sul database vengono comunque inclusi nelle opzioni per evitare campi vuoti.

---

## 8. Avvio, comandi e test

### Primo avvio

```powershell
copy .env.example .env
docker compose up -d --build
```

Prima di avviare, impostare in `.env` almeno `POSTGRES_PASSWORD` e una `SECRET_KEY` casuale.

Servizi disponibili in locale:

- `http://localhost:5173`: frontend Vue
- `http://localhost:8000/docs`: documentazione interattiva delle API
- `http://localhost:8080`: Adminer (Sistema: `PostgreSQL`, Server: `db`, credenziali dal `.env`)

### Test del backend

```powershell
docker compose exec backend pytest -v
```

La suite in `backend/tests/` comprende:

| File | Cosa verifica |
|---|---|
| `test_auth.py` | Registrazione, login, logout, validazioni password/username, cookie |
| `test_exams.py` | esami, calcolo HP e danni, voto/lode, medie, badge `Primo_sangue` |
| `test_game_rules.py` | Funzioni pure di HP, danni, streak, badge e medie |
| `test_profile.py` | Profilo, impostazione `minutes_per_hp`, badge ed eliminazione account |
| `test_sessions.py` | Avvio, vincolo di sessione unica su DB, controlli anti-manomissione, chiusura, streak e badge 10 ore |
| `test_stats.py` | Aggregazione statistiche |
| `test_stored_exams.py` | Catalogo esami e ricerca case-insensitive |

I test lavorano su un database separato (`<POSTGRES_DB>_test`) che viene ricreato da `conftest.py` a ogni test.

### Build del frontend

```powershell
docker compose exec frontend npm run build
```

Genera il bundle statico in `frontend/dist/`.
