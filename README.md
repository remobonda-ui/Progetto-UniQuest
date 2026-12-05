# UniQuest

Backend: Python + FastAPI · Database: PostgreSQL · Frontend: Vue 3 + Vite · Docker Compose

## Avvio

```bash
cp .env.example .env      # solo la prima volta
docker compose up --build
```

- Frontend: http://localhost:5173
- API (Swagger): http://localhost:8000/docs
- Test: `docker compose exec backend pytest`
