# app/security.py
import os
import time
import logging
import requests
from typing import Optional

from dotenv import load_dotenv
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext

from sqlalchemy.orm import Session
from sqlalchemy import text

# Ajusta estas rutas a tu proyecto
from .database import get_db
from . import models

load_dotenv()
logger = logging.getLogger("uvicorn.error")

# ============================================================
# Configuración general
# ============================================================
AUTH_MODE = os.getenv("AUTH_MODE", "local").lower()

# Local (HS256)
SECRET = os.getenv("JWT_SECRET", "change-me")
ALGO_LOCAL = "HS256"

# Keycloak (RS256)
ISSUER = os.getenv("KEYCLOAK_ISSUER")          # ej: "http://localhost:8180/realms/Mente%20Laboral"
AUDIENCE = os.getenv("KEYCLOAK_AUDIENCE")      # ej: "vue-app" (opcional)
JWKS_URL = os.getenv("KEYCLOAK_JWKS_URL")      # opcional, si no, se toma del well-known

# Si tu PK se llama distinto, agrega aquí
USUARIO_PK_CANDIDATES = ("usuario_id", "id", "user_id")

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
auth_scheme = HTTPBearer(auto_error=True)

# ============================================================
# Utilidades básicas
# ============================================================
def hash_password(p: str) -> str:
    return pwd_ctx.hash(p)

def verify_password(p: str, h: str) -> bool:
    return pwd_ctx.verify(p, h)

def create_token(sub: str, extra: Optional[dict] = None) -> str:
    """Token local (HS256) para modo AUTH_MODE=local."""
    payload = {"sub": sub, "exp": int(time.time()) + 60 * 60 * 8}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, SECRET, algorithm=ALGO_LOCAL)

def decode_token_local(token: str) -> dict:
    return jwt.decode(token, SECRET, algorithms=[ALGO_LOCAL])

# ============================================================
# Keycloak helpers (RS256)
# ============================================================
def _get_well_known_url() -> str:
    if not ISSUER:
        raise JWTError("KEYCLOAK_ISSUER (ISSUER) no configurado")
    return f"{ISSUER}/.well-known/openid-configuration"

def _get_jwks_uri() -> str:
    if JWKS_URL:
        return JWKS_URL
    r = requests.get(_get_well_known_url(), timeout=5)
    r.raise_for_status()
    data = r.json()
    jwks_uri = data.get("jwks_uri")
    if not jwks_uri:
        raise JWTError("No se encontró jwks_uri en well-known")
    return jwks_uri

def _get_jwks_keys() -> list[dict]:
    r = requests.get(_get_jwks_uri(), timeout=5)
    r.raise_for_status()
    data = r.json()
    keys = data.get("keys")
    if not isinstance(keys, list):
        raise JWTError("JWKS malformado")
    return keys

def decode_token_keycloak(token: str) -> dict:
    """Decodifica y valida token RS256 emitido por Keycloak."""
    keys = _get_jwks_keys()
    unverified = jwt.get_unverified_header(token)
    rsa_key = next((
        {"kty": k["kty"], "kid": k["kid"], "use": k.get("use"), "n": k["n"], "e": k["e"]}
        for k in keys if k.get("kid") == unverified.get("kid")
    ), None)
    if not rsa_key:
        raise JWTError("No matching JWK for token kid")

    # Si AUDIENCE no está definido, no verifiques aud.
    claims = jwt.decode(
        token,
        rsa_key,
        algorithms=["RS256"],
        issuer=ISSUER,
        options={"verify_aud": AUDIENCE is None},
        audience=AUDIENCE if AUDIENCE else None,
    )
    return claims

# ============================================================
# Dependencias públicas (FastAPI)
# ============================================================
def decode_token(token: str) -> dict:
    return decode_token_keycloak(token) if AUTH_MODE == "keycloak" else decode_token_local(token)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)) -> dict:
    token = credentials.credentials
    try:
        claims = decode_token(token)
        return claims
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token inválido: {e}"
        )

def require_roles(*required_roles: str):
    """Valida roles en realm_access.roles o en 'roles' plano."""
    def _dep(claims: dict = Depends(get_current_user)) -> dict:
        roles = claims.get("roles") or claims.get("realm_access", {}).get("roles", [])
        if not any(r in roles for r in required_roles):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No autorizado")
        return claims
    return _dep

# ============================================================
# Groups → Departamento
# ============================================================
def _extract_groups(claims: dict) -> list[str]:
    """
    Devuelve los grupos del token como lista de strings.
    Acepta valores como '/BancaPersonas' o 'BancaPersonas'.
    """
    g = claims.get("groups")
    return g if isinstance(g, list) else []

def _last_segment(group: str) -> str:
    """'/Empresa/BancaPersonas' -> 'BancaPersonas' ; '/BancaPersonas' -> 'BancaPersonas'"""
    return group.lstrip("/").split("/")[-1] if group else group

def _ensure_departamento_id(db: Session, nombre: Optional[str]) -> Optional[int]:
    """
    Asegura que exista un registro en departamento con nombre_departamento = nombre (case-insensitive).
    Si no existe, lo crea. Devuelve departamento_id o None si nombre es vacío.
    """
    if not nombre:
        return None

    # 1) Buscar por nombre (case-insensitive)
    dep_id = db.execute(
        text("""
            SELECT d.departamento_id
            FROM departamento d
            WHERE lower(d.nombre_departamento) = lower(:n)
            LIMIT 1
        """),
        {"n": nombre}
    ).scalar()

    if dep_id:
        return int(dep_id)

    # 2) Crear si no existe
    dep_id = db.execute(
        text("""
            INSERT INTO departamento (nombre_departamento)
            VALUES (:n)
            RETURNING departamento_id
        """),
        {"n": nombre}
    ).scalar()
    db.commit()

    logger.info("Departamento creado '%s' con id=%s", nombre, dep_id)
    return int(dep_id)

def _resolve_or_create_departamento_id_from_claims(db: Session, claims: dict) -> Optional[int]:
    """
    Toma el PRIMER group del token, obtiene el último segmento como nombre de departamento
    y asegura su existencia (crea si no existe). Devuelve departamento_id.
    """
    groups = _extract_groups(claims)
    logger.info("Token groups=%s", groups)
    if not groups:
        return None
    dept_name = _last_segment(groups[0])  # p.ej. "/BancaPersonas" -> "BancaPersonas"
    return _ensure_departamento_id(db, dept_name)

def _get_usuario_pk(u) -> int:
    for key in USUARIO_PK_CANDIDATES:
        if hasattr(u, key):
            return int(getattr(u, key))
    return int(getattr(u, "id"))

# ============================================================
# Identidad de usuario + asignación de departamento
# ============================================================
def get_current_user_id(
    claims: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> int:
    """
    - Resuelve/crea departamento desde el primer 'group' del token.
    - Busca usuario por email (o crea si no existe).
    - Asigna departamento_id al usuario.
    - Devuelve el PK del usuario (usuario_id/id).
    """
    logger.info(
        "claims.email=%s roles=%s groups=%s",
        claims.get("email"),
        claims.get("realm_access", {}).get("roles"),
        claims.get("groups"),
    )

    # Si el token trajera un ID numérico, úsalo
    for key in ("usuario_id", "user_id", "uid", "id", "sub"):
        v = claims.get(key)
        if isinstance(v, int) or (isinstance(v, str) and v.isdigit()):
            return int(v)

    email    = claims.get("email")
    username = claims.get("preferred_username") or claims.get("username")
    given    = claims.get("given_name") or claims.get("name")
    family   = claims.get("family_name")

    # 1) Asegura departamento y obtén su id
    dept_id = _resolve_or_create_departamento_id_from_claims(db, claims)

    # 2) Busca usuario existente por correo
    u = None
    if email:
        if hasattr(models.Usuario, "correo_electronico"):
            u = db.query(models.Usuario).filter(models.Usuario.correo_electronico == email).first()
        elif hasattr(models.Usuario, "email"):
            u = db.query(models.Usuario).filter(models.Usuario.email == email).first()

    if u:
        # Si existe, actualiza el departamento si cambió o estaba vacío
        if dept_id is not None and hasattr(models.Usuario, "departamento_id"):
            if getattr(u, "departamento_id", None) != dept_id:
                setattr(u, "departamento_id", dept_id)
        db.add(u)
        db.commit()
        db.refresh(u)
        return _get_usuario_pk(u)

    # 3) Crear usuario nuevo
    def _pick_nombre() -> str:
        base = (given or (username or "").split("@")[0] or (email or "").split("@")[0] or "Usuario").strip()
        return base or "Usuario"

    nuevo = models.Usuario()
    if hasattr(models.Usuario, "nombre"):             setattr(nuevo, "nombre", _pick_nombre())
    if hasattr(models.Usuario, "apellido"):           setattr(nuevo, "apellido", (family or "").strip())
    if hasattr(models.Usuario, "correo_electronico"): setattr(nuevo, "correo_electronico", email or f"{(username or 'usuario')}@noemail.local")
    elif hasattr(models.Usuario, "email"):            setattr(nuevo, "email", email or f"{(username or 'usuario')}@noemail.local")
    if hasattr(models.Usuario, "rol") and getattr(nuevo, "rol", None) is None:
        setattr(nuevo, "rol", "Empleado")
    if dept_id is not None and hasattr(models.Usuario, "departamento_id"):
        setattr(nuevo, "departamento_id", dept_id)

    db.add(nuevo)
    try:
        db.commit()
    except Exception:
        db.rollback()
        # Si hay colisión de email único, recupéralo y actualiza depto
        if email:
            if hasattr(models.Usuario, "correo_electronico"):
                existing = db.query(models.Usuario).filter(models.Usuario.correo_electronico == email).first()
            elif hasattr(models.Usuario, "email"):
                existing = db.query(models.Usuario).filter(models.Usuario.email == email).first()
            else:
                existing = None
            if existing:
                if dept_id is not None and hasattr(models.Usuario, "departamento_id"):
                    if getattr(existing, "departamento_id", None) != dept_id:
                        setattr(existing, "departamento_id", dept_id)
                        db.add(existing)
                        db.commit()
                        db.refresh(existing)
                return _get_usuario_pk(existing)
        raise

    db.refresh(nuevo)
    return _get_usuario_pk(nuevo)
