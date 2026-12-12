# TODO Backend

Lista delle cose da fare sul backend, in ordine di priorità.
Quando finisci un punto, metti una `x` tra le parentesi: `- [x]`.

---

## 1. Sessioni di studio (`routers/sessions.py`, file nuovo)

Funzionano come un timer Pomodoro: si avvia la sessione, il timer gira nel browser, poi si chiude.

- [ ] `POST /api/sessions`: avvia una sessione (`StudySessionStart`) → `StudySessionResponse` con stato `attiva`.
  Controllare che l'esame esista e sia dell'utente (altrimenti `404`).
  Decidere se si può avere più di una sessione attiva alla volta.
- [ ] `POST /api/sessions/{id}/complete`: chiude la sessione (`StudySessionEnd`) → `StudySessionLogResult`.
- [ ] `POST /api/sessions/{id}/interrupt`: come `complete`, ma con stato `interrotta`.
  Decidere se i minuti di una sessione interrotta fanno danno al mostro
- [ ] Rifiutare `study_minutes` più grandi del tempo passato da `started_at`.
- [ ] Rifiutare la chiusura di una sessione già chiusa (`409`).
- [ ] `GET /api/sessions?exam_id=...`: lista delle sessioni dell'utente (tutte, o di un esame).
- [ ] Test in `tests/test_sessions.py`.

## 2. Streak (`game_rules.py`)

- [x] Funzione che aggiorna `current_streak`, `best_streak` e `last_study_at` quando si chiude una sessione:
  - stesso giorno dell'ultima sessione → la streak non cambia;
  - giorno dopo → `current_streak + 1`;
  - più di un giorno dopo → la streak riparte da 1;
  - se `current_streak` supera `best_streak`, aggiornare anche `best_streak`.
- [x] Test in `tests/test_game_rules.py`.

## 3. Badge

- [x*] Sostituire il `test_badge` in `config.py` con i badge veri:
  streak di 7 giorni (`STREAK_SHORT_BADGE_DAYS`), streak di 30 giorni (`STREAK_LONG_BADGE_DAYS`),
  10 ore di studio (`TEN_HOURS_BADGE_MINUTES`), e altri se servono.
- [x] Funzione che, dopo una sessione, controlla quali badge sono stati appena sbloccati e li salva in `user_badges`.
  Restituirli in `newly_unlocked_badges`.
- [x] `GET /api/profile/badges`: tutti i badge, con quali sono sbloccati e quando.
- [x] Test.

## 4. Profilo e impostazioni
Mancano altre cose da modificare nelle impostazioni del profilo

- [x] `GET /api/profile` → `UserProfileResponse` (con la lista dei badge sbloccati).
- [x] `PATCH /api/profile/settings` → cambia `minutes_per_hp` (`UserSettingsUpdate`).
- [x] Test.

## 5. Catalogo esami (`stored_exams`)

- [x] Riempire la tabella con una lista di esami (nome + CFU) all'avvio, se è vuota.
- [x] `GET /api/stored-exams?search=...`: cerca un esame nel catalogo, così l'utente lo sceglie invece di scriverlo a mano.
- [ ] Test.

## 6. Statistiche

- [ ] `GET /api/stats`: minuti totali, minuti per esame, minuti per settimana (per una dashboard nel frontend).
