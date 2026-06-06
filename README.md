# Mente Laboral

Proyecto de salud mental laboral con frontend en Vue, backend en FastAPI,
autenticacion con Keycloak y persistencia en PostgreSQL.

## Estructura

- `Frontend/`: aplicacion Vue.
- `backend/`: API FastAPI.
- `themes/`: tema personalizado para Keycloak.
- `docker-compose.yml`: servicios de Keycloak y PostgreSQL para Keycloak.

## Configuracion

1. Copia `backend/.env.example` a `backend/.env`.
2. Ajusta `DATABASE_URL` con la base de datos de la aplicacion.
3. Levanta Keycloak con Docker Compose si vas a usar `AUTH_MODE=keycloak`.

> Nota: el backend refleja tablas existentes desde PostgreSQL. Para ejecutarlo
> completo se necesita la base `MenteLaboral` con su schema/dump cargado.

## Frontend

```bash
cd Frontend
npm install
npm run serve
```

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Pruebas realizadas

- Frontend: `npm run lint`
- Frontend: `npm run build`
- Backend: `python3 -m compileall app`
