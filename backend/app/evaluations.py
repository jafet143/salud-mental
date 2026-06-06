# routers/evaluations.py
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from sqlalchemy import text
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from .database import get_db
from .security import get_current_user
router = APIRouter(prefix="/evaluations", tags=["evaluations"])

# ---------- Schemas ----------
class EvaluationCard(BaseModel):
    evaluacion_id: int
    cuestionario_id: int
    codigo: str
    descripcion: Optional[str] = None
    ventana_inicio: Optional[datetime] = None
    ventana_fin: Optional[datetime] = None
    disponible: bool

class OptionOut(BaseModel):
    id: int
    etiqueta: str
    valor: int
    pregunta_id: int

class QuestionOut(BaseModel):
    id: int
    texto: str
    orden: int
    opciones: List[OptionOut]

class EvaluationDetail(BaseModel):
    evaluacion_id: int
    cuestionario_id: int
    codigo: str
    titulo: str
    descripcion: Optional[str]
    preguntas: List[QuestionOut]

class AnswerItem(BaseModel):
    pregunta_id: int
    valor: int  # p. ej. 0..3 o 0..4 según el formulario

class SubmitAnswersIn(BaseModel):
    respuestas: List[AnswerItem] = Field(..., min_items=1)

class SubmitAnswersOut(BaseModel):
    ok: bool
    evaluacion_id: int
    total: int
    riesgo_id: Optional[int]
    riesgo_color: Optional[str]

# ---------- Helpers ----------
def now_utc() -> datetime:
    return datetime.now(timezone.utc)

# ---------- Endpoints ----------

@router.get("/pending", response_model=List[EvaluationCard])
def list_pending(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user)
):
    """
    Devuelve evaluaciones asignadas al usuario con sus ventanas de vigencia
    y flag 'disponible' (now() entre inicio y fin).
    """
    q = text("""
        SELECT
            e.id                AS evaluacion_id,
            e.cuestionario_id   AS cuestionario_id,
            c.codigo            AS codigo,
            COALESCE(c.descripcion, c.titulo) AS descripcion,
            e.ventana_inicio,
            e.ventana_fin,
            (NOW() AT TIME ZONE 'UTC' BETWEEN e.ventana_inicio AND e.ventana_fin) AS disponible
        FROM ml_evaluacion e
        JOIN ml_cuestionario c ON c.id = e.cuestionario_id
        WHERE e.usuario_id = :uid
          AND e.estado IN ('pendiente','en_progreso')
        ORDER BY c.orden NULLS LAST, c.codigo
    """)
    rows = db.execute(q, {"uid": user_id}).mappings().all()
    return [EvaluationCard(**r) for r in rows]


@router.get("/{evaluacion_id}", response_model=EvaluationDetail)
def get_evaluation(
    evaluacion_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user)
):
    # Cabecera evaluación + cuestionario
    head = db.execute(text("""
        SELECT e.id AS evaluacion_id, e.cuestionario_id, c.codigo, c.titulo, c.descripcion
        FROM ml_evaluacion e
        JOIN ml_cuestionario c ON c.id = e.cuestionario_id
        WHERE e.id = :eid AND e.usuario_id = :uid
    """), {"eid": evaluacion_id, "uid": user_id}).mappings().first()
    if not head:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")

    # Preguntas
    qs = db.execute(text("""
        SELECT p.id, p.texto, COALESCE(p.orden, 9999) AS orden
        FROM ml_pregunta p
        WHERE p.cuestionario_id = :cid
        ORDER BY orden, id
    """), {"cid": head["cuestionario_id"]}).mappings().all()

    if not qs:
        return EvaluationDetail(
            evaluacion_id=head["evaluacion_id"],
            cuestionario_id=head["cuestionario_id"],
            codigo=head["codigo"],
            titulo=head["titulo"],
            descripcion=head["descripcion"],
            preguntas=[]
        )

    pregunta_ids = [q["id"] for q in qs]
    opts = db.execute(text("""
        SELECT o.id, o.pregunta_id, o.etiqueta, o.valor
        FROM ml_pregunta_opcion o
        WHERE o.pregunta_id = ANY(:pids)
        ORDER BY o.pregunta_id, o.valor
    """), {"pids": pregunta_ids}).mappings().all()

    opciones_by_p = {}
    for o in opts:
        opciones_by_p.setdefault(o["pregunta_id"], []).append(OptionOut(
            id=o["id"], etiqueta=o["etiqueta"], valor=o["valor"], pregunta_id=o["pregunta_id"]
        ))

    preguntas = [
        QuestionOut(id=q["id"], texto=q["texto"], orden=q["orden"], opciones=opciones_by_p.get(q["id"], []))
        for q in qs
    ]

    return EvaluationDetail(
        evaluacion_id=head["evaluacion_id"],
        cuestionario_id=head["cuestionario_id"],
        codigo=head["codigo"],
        titulo=head["titulo"],
        descripcion=head["descripcion"],
        preguntas=preguntas
    )


@router.post("/{evaluacion_id}/answers", response_model=SubmitAnswersOut)
def submit_answers(
    evaluacion_id: int,
    payload: SubmitAnswersIn,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user)
):
    # Validar evaluación y ventana
    ev = db.execute(text("""
        SELECT e.id, e.usuario_id, e.cuestionario_id, e.estado,
               e.ventana_inicio, e.ventana_fin
        FROM ml_evaluacion e
        WHERE e.id = :eid AND e.usuario_id = :uid
        FOR UPDATE
    """), {"eid": evaluacion_id, "uid": user_id}).mappings().first()

    if not ev:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")

    now = now_utc()
    if not (ev["ventana_inicio"] and ev["ventana_fin"] and ev["ventana_inicio"] <= now <= ev["ventana_fin"]):
        raise HTTPException(status_code=400, detail="Fuera de la ventana de disponibilidad")

    # Limpiar respuestas anteriores (o podrías hacer UPSERT)
    db.execute(text("DELETE FROM ml_evaluacion_respuesta WHERE evaluacion_id = :eid"), {"eid": evaluacion_id})

    # Insertar respuestas
    ins = text("""
        INSERT INTO ml_evaluacion_respuesta (evaluacion_id, pregunta_id, valor)
        VALUES (:eid, :pid, :val)
    """)
    total = 0
    for a in payload.respuestas:
        db.execute(ins, {"eid": evaluacion_id, "pid": a.pregunta_id, "val": a.valor})
        total += int(a.valor)

    # Calcular riesgo según rangos del cuestionario
    risk = db.execute(text("""
        SELECT r.id AS riesgo_id, r.color
        FROM ml_nivel_riesgo r
        WHERE r.cuestionario_id = :cid
          AND :total BETWEEN r.rango_min AND r.rango_max
        ORDER BY r.rango_min DESC
        LIMIT 1
    """), {"cid": ev["cuestionario_id"], "total": total}).mappings().first()

    riesgo_id = risk["riesgo_id"] if risk else None
    riesgo_color = risk["color"] if risk else None

    # Cerrar evaluación
    db.execute(text("""
        UPDATE ml_evaluacion
        SET estado = 'finalizada',
            fecha_fin = NOW() AT TIME ZONE 'UTC',
            puntaje_total = :total,
            riesgo_id = :rid
        WHERE id = :eid
    """), {"eid": evaluacion_id, "total": total, "rid": riesgo_id})

    db.commit()
    return SubmitAnswersOut(ok=True, evaluacion_id=evaluacion_id, total=total,
                            riesgo_id=riesgo_id, riesgo_color=riesgo_color)
