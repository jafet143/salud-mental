    # app/forms.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Dict, Any
from .database import get_db
from .security import get_current_user
from . import models

router = APIRouter(prefix="/forms", tags=["forms"])

@router.get("/{code}")
def get_form_by_code(code: str, _=Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    # code = "PHQ-9" | "GAD-7" | "PSS" (ver CHECK de la tabla cuestionario)
    c = db.execute(select(models.Cuestionario).where(models.Cuestionario.c.tipo == code)).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Formulario no encontrado")
    cid = getattr(c, "cuestionario_id")
    qs = db.execute(
        select(models.Pregunta)
        .where(models.Pregunta.c.cuestionario_id == cid)
        .order_by(models.Pregunta.c.orden.asc())
    ).scalars().all()
    questions = [{
        "id": getattr(q, "pregunta_id"),
        "position": getattr(q, "orden"),
        "text": getattr(q, "texto_pregunta"),
        "type": "single_choice",
        "options_json": None
    } for q in qs]
    return {
        "id": cid,
        "code": getattr(c, "tipo"),
        "title": getattr(c, "tipo"),
        "description": getattr(c, "descripcion"),
        "questions": questions
    }
