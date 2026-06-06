import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt
from functools import lru_cache

OIDC_BASE = "http://localhost:8180/realms/Mente Laboral/.well-known/openid-configuration"
CLIENT_ID = "vue-app"

security = HTTPBearer(auto_error=False)

@lru_cache
def get_openid_config():
    r = httpx.get(OIDC_BASE, timeout=10)
    r.raise_for_status()
    return r.json()

@lru_cache
def get_jwks():
    jwks_uri = get_openid_config()["jwks_uri"]
    r = httpx.get(jwks_uri, timeout=10)
    r.raise_for_status()
    return r.json()

def get_key(kid: str):
    for k in get_jwks()["keys"]:
        if k["kid"] == kid:
            return k
    return None

async def get_current_user(token: HTTPAuthorizationCredentials = Depends(security)):
    if token is None:
        raise HTTPException(status_code=401, detail="Token faltante")
    token = token.credentials
    try:
        header = jwt.get_unverified_header(token)
        key_dict = get_key(header["kid"])
        if not key_dict:
            raise HTTPException(status_code=401, detail="kid desconocido")
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(key_dict)

        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=CLIENT_ID,                # verifica aud=vue-app
            options={"verify_at_hash": False}, # evita problemas al no usar at_hash en PKCE
        )
        return claims
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token inválido: {e}")

def require_roles(*roles):
    def dep(claims = Depends(get_current_user)):
        realm_roles = claims.get("realm_access", {}).get("roles", [])
        if not set(roles).issubset(set(realm_roles)):
            raise HTTPException(status_code=403, detail="Permisos insuficientes")
        return claims
    return dep
