# app/routes_admin.py
from fastapi import APIRouter, Depends, HTTPException, status, FastAPI, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, delete, insert, update
from typing import List, Dict, Any
from .database import get_db
from .security import get_current_user, require_roles
from . import models

from datetime import date, timedelta

app = FastAPI(title="API Mente Laboral")

router = APIRouter(prefix="/admin", tags=["admin"])

origins = [
    "http://localhost:8080",
    "http://localhost:8081",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8081",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/ping")
def ping():
    return {"msg": "pong"}

@router.get("/config")
def get_config(_=Depends(get_current_user), db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.execute(
        select(
            models.Cuestionario.cuestionario_id,
            models.Cuestionario.tipo,
            models.Cuestionario.activo,
            models.Cuestionario.periocidad_dias,
            models.Cuestionario.ventana_vigencia_dias,
            models.Cuestionario.ultima_activacion,
        )
    ).all()

    salida = []
    for cuestionario_id, tipo, activo, periocidad_dias, ventana, ultima in rows:
        niveles = db.execute(
            select(models.NivelRiesgo)
            .where(models.NivelRiesgo.cuestionario_id == cuestionario_id)
            .order_by(models.NivelRiesgo.rango_min.asc())
        ).scalars().all()

        salida.append({
            "cuestionario_id": cuestionario_id,
            "tipo": tipo,
            "activo": bool(activo),
            "periocidad_dias": periocidad_dias,
            "ventana_vigencia_dias": ventana,
            "ultima_activacion": ultima,
            "niveles": [{
                "riesgo_id": n.riesgo_id,
                "rango_min": n.rango_min,
                "rango_max": n.rango_max,
                "color": n.color,
                "accion_sugerida": n.accion_sugerida,
            } for n in niveles]
        })
    return salida

@router.put("/config")
def put_config(
    items: List[Dict[str, Any]] = Body(...),
    _=Depends(require_roles("Admin")),
    db: Session = Depends(get_db),
):
    if not isinstance(items, list):
        raise HTTPException(status_code=422, detail="El cuerpo debe ser un array JSON")

    def to_int_or_none(v):
        if v in (None, "", "null"):
            return None
        try:
            return int(v)
        except Exception:
            return None

    for item in items:
        cid = item.get("cuestionario_id")
        if not cid:
            raise HTTPException(status_code=400, detail="Falta cuestionario_id")

        # estado solicitado
        activo_nuevo = bool(item.get("activo", False))
        per_enviado = to_int_or_none(item.get("periocidad_dias"))  # OJO: 'periocidad_dias'
        ven = to_int_or_none(item.get("ventana_vigencia_dias"))

        # leer estado actual
        cur = db.execute(
            select(models.Cuestionario).where(models.Cuestionario.cuestionario_id == cid)
        ).scalar_one_or_none()
        if not cur:
            raise HTTPException(status_code=404, detail=f"Cuestionario {cid} no existe")

        # valor efectivo de periodicidad: si no envías, se mantiene el que hay
        peri_efectiva = per_enviado if per_enviado is not None else cur.periocidad_dias

        # regla: si se activa, debe existir periodicidad >= 1
        if activo_nuevo and (peri_efectiva is None or peri_efectiva < 1):
            raise HTTPException(
                status_code=422,
                detail=f"periocidad_dias inválido (>=1) para cuestionario {cid} cuando activo=true",
            )

        # ultima_activacion: solo cuando pasa de inactivo -> activo
        ultima = cur.ultima_activacion
        if activo_nuevo and not cur.activo:
            ultima = date.today()

        # construir diccionario de update SIN meter None para no “borrar”
        values = {
            "activo": activo_nuevo,
            "ventana_vigencia_dias": ven,
            "ultima_activacion": ultima,
        }
        # solo escribimos periocidad_dias si mandaste un número o si necesitamos
        # salvar la peri_efectiva por consistencia
        if peri_efectiva is not None:
            values["periocidad_dias"] = peri_efectiva
        

                # --- FECHAS COHERENTES PARA NO ROMPER LA CHECK ---
        # Si el cuestionario queda ACTIVO y tenemos 'ultima' y 'ven' válidos,
        # fijamos una ventana [inicio = ultima, fin = ultima + (ven-1)] inclusiva.
        if activo_nuevo and ultima and (ven is not None) and ven >= 1:
            values["fecha_inicio"] = ultima
            values["fecha_fin"] = ultima + timedelta(days=ven - 1)
        else:
            # Opcional: si queda INACTIVO, puedes limpiar fechas para evitar conflictos
            # (útil si hubo datos viejos inválidos)
            if not activo_nuevo:
                values["fecha_inicio"] = None
                values["fecha_fin"] = None


        db.execute(
            update(models.Cuestionario)
            .where(models.Cuestionario.cuestionario_id == cid)
            .values(**values)
        )
        # ---- actualizar/insertar niveles SIN borrar los existentes ----
        if "niveles" in item:
            niveles = item.get("niveles") or []

            for n in niveles:
                # validación básica
                try:
                    rmin = int(n["rango_min"])
                    rmax = int(n["rango_max"])
                except Exception:
                    raise HTTPException(status_code=422, detail="rango_min/rango_max deben ser enteros")

                if rmin > rmax:
                    raise HTTPException(status_code=422, detail="rango_min no puede ser mayor que rango_max")

                rid = n.get("riesgo_id")
                vals = {
                    "rango_min": rmin,
                    "rango_max": rmax,
                    "color": n["color"],
                    "accion_sugerida": n.get("accion_sugerida"),
                }

                if rid:
                    # UPDATE si ese riesgo pertenece a este cuestionario; si no, lo tratamos como nuevo
                    existe = db.execute(
                        select(models.NivelRiesgo.riesgo_id).where(
                            models.NivelRiesgo.riesgo_id == rid,
                            models.NivelRiesgo.cuestionario_id == cid,
                        )
                    ).scalar_one_or_none()

                    if existe:
                        db.execute(
                            update(models.NivelRiesgo)
                            .where(
                                models.NivelRiesgo.riesgo_id == rid,
                                models.NivelRiesgo.cuestionario_id == cid,
                            )
                            .values(**vals)
                        )
                    else:
                        db.execute(
                            insert(models.NivelRiesgo).values(
                                cuestionario_id=cid,
                                **vals,
                            )
                        )
                else:
                    # INSERT para niveles nuevos (sin riesgo_id)
                    db.execute(
                        insert(models.NivelRiesgo).values(
                            cuestionario_id=cid,
                            **vals,
                        )
                    )


    db.commit()
    return {"ok": True}

# --- Recursos ---

from typing import Any, Dict, List
from fastapi import HTTPException, Depends, status
from sqlalchemy import select, insert, update, delete
from sqlalchemy.orm import Session

# -------- Helper: normaliza riesgo_ids --------
def _coerce_riesgo_ids(raw) -> List[int]:
    """
    Convierte raw en lista de enteros sin duplicados.
    Acepta: None, int, str, list[int|str].
    """
    if raw is None or raw == "":
        return []
    if isinstance(raw, (int, str)):
        raw = [raw]
    try:
        ids = [int(x) for x in raw]
    except Exception:
        raise HTTPException(status_code=422, detail="riesgo_ids debe ser una lista de enteros")
    return sorted(set(ids))


# -------- GET lista (tu versión, solo casteos) --------
# --- helpers ---
def _coerce_riesgo_ids(raw) -> list[int]:
    """Devuelve lista de enteros sin duplicados a partir de int|str|list|None."""
    if raw is None or raw == "":
        return []
    if isinstance(raw, (int, str)):
        raw = [raw]
    try:
        ids = [int(x) for x in raw]
    except Exception:
        raise HTTPException(status_code=422, detail="riesgo_ids debe ser una lista de enteros")
    # quita duplicados y ordena para respuestas estables
    return sorted(set(ids))


@router.get("/recursos")
def list_recursos(_=Depends(get_current_user), db: Session = Depends(get_db)):
    recursos = db.execute(select(models.Recurso)).scalars().all()
    salida = []
    for r in recursos:
        rec_id = int(getattr(r, "recurso_id"))
        rels = db.execute(
            select(models.RiesgoRecurso.riesgo_id).where(models.RiesgoRecurso.recurso_id == rec_id)
        ).scalars().all()
        salida.append({
            "id": rec_id,
            "tipo": getattr(r, "tipo"),
            "titulo": getattr(r, "titulo"),
            "enlace": getattr(r, "enlace"),
            "riesgo_ids": [int(x) for x in rels],
        })
    return salida


@router.get("/recursos/{recurso_id}")
def get_recurso(recurso_id: int, _=Depends(get_current_user), db: Session = Depends(get_db)):
    r = db.execute(
        select(models.Recurso).where(models.Recurso.recurso_id == recurso_id)
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Recurso no encontrado")

    riesgo_ids = db.execute(
        select(models.RiesgoRecurso.riesgo_id).where(models.RiesgoRecurso.recurso_id == recurso_id)
    ).scalars().all()

    return {
        "id": int(getattr(r, "recurso_id")),
        "tipo": getattr(r, "tipo"),
        "titulo": getattr(r, "titulo"),
        "enlace": getattr(r, "enlace"),
        "riesgo_ids": [int(x) for x in riesgo_ids],
    }


@router.post("/recursos", status_code=status.HTTP_201_CREATED)
def create_recurso(body: Dict[str, Any], _=Depends(require_roles("Admin")), db: Session = Depends(get_db)):
    tipo   = str(body.get("tipo", "")).strip()
    titulo = str(body.get("titulo", "")).strip()
    enlace = str(body.get("enlace", "")).strip()
    if not (tipo and titulo and enlace):
        raise HTTPException(status_code=422, detail="Campos obligatorios: tipo, titulo, enlace")

    riesgo_ids = _coerce_riesgo_ids(body.get("riesgo_ids"))

    try:
        rec_id = db.execute(
            insert(models.Recurso)
            .values(tipo=tipo, titulo=titulo, enlace=enlace)
            .returning(models.Recurso.recurso_id)
        ).scalar_one()
        rec_id = int(rec_id)

        if riesgo_ids:
            db.execute(
                insert(models.RiesgoRecurso),
                [{"recurso_id": rec_id, "riesgo_id": rid} for rid in riesgo_ids]
            )

        db.commit()
        return {"id": rec_id, "tipo": tipo, "titulo": titulo, "enlace": enlace, "riesgo_ids": riesgo_ids}
    except Exception:
        db.rollback()
        raise


@router.put("/recursos/{recurso_id}")
def update_recurso(recurso_id: int, body: Dict[str, Any], _=Depends(require_roles("Admin")), db: Session = Depends(get_db)):
    existe = db.execute(
        select(models.Recurso.recurso_id).where(models.Recurso.recurso_id == recurso_id)
    ).scalar_one_or_none()
    if not existe:
        raise HTTPException(status_code=404, detail="Recurso no encontrado")

    tipo   = str(body.get("tipo", "")).strip()
    titulo = str(body.get("titulo", "")).strip()
    enlace = str(body.get("enlace", "")).strip()
    if not (tipo and titulo and enlace):
        raise HTTPException(status_code=422, detail="Campos obligatorios: tipo, titulo, enlace")

    nuevos = set(_coerce_riesgo_ids(body.get("riesgo_ids")))

    try:
        # Actualiza recurso
        db.execute(
            update(models.Recurso)
            .where(models.Recurso.recurso_id == recurso_id)
            .values(tipo=tipo, titulo=titulo, enlace=enlace)
        )

        # Sincroniza relaciones (diff)
        actuales = set(db.execute(
            select(models.RiesgoRecurso.riesgo_id).where(models.RiesgoRecurso.recurso_id == recurso_id)
        ).scalars().all())

        a_borrar  = actuales - nuevos
        a_agregar = nuevos   - actuales

        if a_borrar:
            db.execute(
                delete(models.RiesgoRecurso).where(
                    models.RiesgoRecurso.recurso_id == recurso_id,
                    models.RiesgoRecurso.riesgo_id.in_(a_borrar)
                )
            )
        if a_agregar:
            db.execute(
                insert(models.RiesgoRecurso),
                [{"recurso_id": recurso_id, "riesgo_id": rid} for rid in a_agregar]
            )

        db.commit()
        return {"id": int(recurso_id), "tipo": tipo, "titulo": titulo, "enlace": enlace, "riesgo_ids": sorted(nuevos)}
    except Exception:
        db.rollback()
        raise


@router.delete("/recursos/{recurso_id}", status_code=204)
def delete_recurso(recurso_id: int, _=Depends(require_roles("Admin")), db: Session = Depends(get_db)):
    try:
        db.execute(delete(models.RiesgoRecurso).where(models.RiesgoRecurso.recurso_id == recurso_id))
        db.execute(delete(models.Recurso).where(models.Recurso.recurso_id == recurso_id))
        db.commit()
        return None
    except Exception:
        db.rollback()
        raise
