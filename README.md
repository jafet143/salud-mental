# Mente Laboral

Proyecto de salud mental laboral con frontend en Vue, backend en FastAPI,
autenticacion con Keycloak y persistencia en PostgreSQL.

## Estructura

- `Frontend/`: aplicacion Vue.
- `backend/`: API FastAPI.
- `themes/`: tema personalizado para Keycloak.
- `docker-compose.yml`: servicios de PostgreSQL de la aplicacion, Keycloak y
  PostgreSQL para Keycloak.
- `backend/db/init.sql`: schema y datos iniciales para levantar la base local
  `MenteLaboral`.

## Configuracion

1. Copia `backend/.env.example` a `backend/.env`.
2. Ajusta `DATABASE_URL` con la base de datos de la aplicacion.
3. Para desarrollo local puedes usar `AUTH_MODE=local`.
4. Levanta Keycloak con Docker Compose si vas a usar `AUTH_MODE=keycloak`.

## Base de datos local

```bash
docker compose up -d app-postgres
```

El servicio `app-postgres` crea la base `MenteLaboral` y carga
`backend/db/init.sql` automaticamente cuando el volumen se inicializa por
primera vez. Si necesitas aplicar el script manualmente:

```bash
docker compose exec -T app-postgres psql -U postgres -d MenteLaboral -f /docker-entrypoint-initdb.d/01-init.sql
```

> Nota: el backend refleja tablas existentes desde PostgreSQL. Para ejecutarlo
> completo se necesita la base `MenteLaboral` con su schema cargado.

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
