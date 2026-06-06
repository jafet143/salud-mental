from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from .security import get_current_user, get_current_user_id, require_roles
from .routes_admin import router as admin_router
from .routes_eval import router as eval_router
from .routes_reco  import router as reco_router
from .routes_results import router as results_router  

app = FastAPI(title="API Mente Laboral")

origins = ["http://localhost:5173", "http://localhost:8080", "http://localhost:8081"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/debug/auth")
def debug_auth(claims: dict = Depends(get_current_user),
               uid: int = Depends(get_current_user_id)):
    return {"claims_keys": list(claims.keys()), "resolved_user_id": uid}


@app.get("/me")
def me(claims: dict = Depends(get_current_user)):
    return {
        "sub": claims.get("sub"),
        "preferred_username": claims.get("preferred_username"),
        "email": claims.get("email"),
        "roles": claims.get("roles") or claims.get("realm_access", {}).get("roles", []),
        "aud": claims.get("aud"),
    }

@app.get("/admin/data")
def admin_only(_=Depends(require_roles("Admin"))):
    return {"secret": "solo admins"}

# Registra routers
app.include_router(admin_router)
app.include_router(eval_router)
app.include_router(reco_router)
app.include_router(results_router)
# app.include_router(auth_router)  # si tienes el router de auth
