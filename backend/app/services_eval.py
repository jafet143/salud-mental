from datetime import date
from typing import Dict, List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import text

from .schemas_eval import (
    EvaluationCard, EvaluationDetail, QuestionOut, OptionOut,
    SubmitAnswersIn, SubmitAnswersOut
)

def _today() -> date:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).date()

# ------- LIST PENDING (por cuestionario y ventana global) -------
def list_pending(db: Session, user_id: int) -> List[EvaluationCard]:
    """
    Devuelve todos los cuestionarios con su ventana y si el usuario ya completó
    todas las preguntas en la ventana actual.
    """
    q = text("""
      WITH base AS (
        SELECT
          c.cuestionario_id,
          c.tipo,
          c.descripcion,
          c.fecha_inicio,
          c.fecha_fin,
          c.activo
        FROM cuestionario c
      ),
      pq AS (
        SELECT p.cuestionario_id, COUNT(*) AS total_preg
        FROM pregunta p
        GROUP BY p.cuestionario_id
      ),
      ur AS (
        -- respuestas del usuario, solo dentro de la ventana del cuestionario
        SELECT
          p.cuestionario_id,
          COUNT(DISTINCT r.pregunta_id) AS resp_distintas
        FROM respuesta r
        JOIN pregunta p ON p.pregunta_id = r.pregunta_id
        JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
        WHERE r.usuario_id = :uid
          AND c.fecha_inicio IS NOT NULL
          AND c.fecha_fin IS NOT NULL
          AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
        GROUP BY p.cuestionario_id
      )
      SELECT
        b.cuestionario_id,
        b.tipo,
        b.descripcion,
        b.fecha_inicio,
        b.fecha_fin,
        (b.activo = TRUE
         AND b.fecha_inicio IS NOT NULL
         AND b.fecha_fin IS NOT NULL
         AND CURRENT_DATE BETWEEN b.fecha_inicio AND b.fecha_fin) AS disponible,
        (COALESCE(ur.resp_distintas,0) >= COALESCE(pq.total_preg,0)) AS completado
      FROM base b
      LEFT JOIN pq  ON pq.cuestionario_id  = b.cuestionario_id
      LEFT JOIN ur  ON ur.cuestionario_id  = b.cuestionario_id
      ORDER BY b.tipo
    """)
    rows = db.execute(q, {"uid": user_id}).mappings().all()
    return [EvaluationCard(**r) for r in rows]

# ------- GET DETAIL (preguntas y opciones) -------
def get_evaluation(db: Session, user_id: int, cuestionario_id: int) -> Optional[EvaluationDetail]:
    head = db.execute(text("""
      SELECT cuestionario_id, tipo, descripcion, fecha_inicio, fecha_fin, activo
      FROM cuestionario
      WHERE cuestionario_id = :cid
    """), {"cid": cuestionario_id}).mappings().first()
    if not head:
        return None

    # estado del usuario en la ventana actual
    st = db.execute(text("""
      WITH cnt_p AS (
        SELECT COUNT(*) AS n FROM pregunta WHERE cuestionario_id = :cid
      ),
      cnt_r AS (
        SELECT COUNT(DISTINCT r.pregunta_id) AS n
        FROM respuesta r
        JOIN pregunta p ON p.pregunta_id = r.pregunta_id
        JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
        WHERE r.usuario_id = :uid
          AND c.cuestionario_id = :cid
          AND c.fecha_inicio IS NOT NULL
          AND c.fecha_fin IS NOT NULL
          AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
      )
      SELECT
        (COALESCE(cnt_r.n,0) >= cnt_p.n) AS completado,
        ( :activo = TRUE
          AND :fi IS NOT NULL AND :ff IS NOT NULL
          AND CURRENT_DATE BETWEEN :fi AND :ff
        ) AS dentro
      FROM cnt_p LEFT JOIN cnt_r ON 1=1
    """), {
        "uid": user_id,
        "cid": cuestionario_id,
        "activo": bool(head["activo"]),
        "fi": head["fecha_inicio"],
        "ff": head["fecha_fin"],
    }).mappings().first()

    completado = bool(st["completado"])
    dentro = bool(st["dentro"])
    disponible = dentro and not completado

    qs = db.execute(text("""
      SELECT p.pregunta_id, p.texto_pregunta, p.orden
      FROM pregunta p
      WHERE p.cuestionario_id = :cid
      ORDER BY p.orden, p.pregunta_id
    """), {"cid": cuestionario_id}).mappings().all()

    def opciones_por_tipo(tipo: str) -> list[OptionOut]:
        tipo = (tipo or '').upper()
        if tipo in ('PHQ-9', 'GAD-7'):
            labels = ['Nunca','Varios días','Más de la mitad de los días','Casi todos los días']
        else:
            labels = ['Nunca','Casi nunca','A veces','A menudo']
        return [OptionOut(valor=i, etiqueta=labels[i]) for i in range(4)]

    opts = opciones_por_tipo(head["tipo"])
    preguntas = [
        QuestionOut(
            pregunta_id=r["pregunta_id"],
            texto=r["texto_pregunta"],
            orden=r["orden"],
            opciones=opts
        ) for r in qs
    ]

    return EvaluationDetail(
        cuestionario_id=head["cuestionario_id"],
        tipo=head["tipo"],
        descripcion=head["descripcion"],
        fecha_inicio=str(head["fecha_inicio"]) if head["fecha_inicio"] else None,
        fecha_fin=str(head["fecha_fin"]) if head["fecha_fin"] else None,
        disponible=disponible,
        completado=completado,
        preguntas=preguntas
    )


# ------- SUBMIT (guardar en 'respuesta') -------
def submit_answers(db: Session, user_id: int, cuestionario_id: int, payload: SubmitAnswersIn) -> SubmitAnswersOut:
    # ventana actual del cuestionario
    win = db.execute(text("""
      SELECT fecha_inicio, fecha_fin FROM cuestionario WHERE cuestionario_id = :cid
    """), {"cid": cuestionario_id}).mappings().first()
    if not win or not win["fecha_inicio"] or not win["fecha_fin"]:
        raise RuntimeError("WINDOW_CLOSED")

    # borrar respuestas previas del usuario para estas preguntas dentro de la ventana
    pids = [a.pregunta_id for a in payload.respuestas]
    if pids:
        db.execute(text("""
          DELETE FROM respuesta r
          USING pregunta p, cuestionario c
          WHERE r.pregunta_id = p.pregunta_id
            AND p.cuestionario_id = c.cuestionario_id
            AND r.usuario_id = :uid
            AND c.cuestionario_id = :cid
            AND r.pregunta_id = ANY(:pids)
            AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
        """), {"uid": user_id, "cid": cuestionario_id, "pids": pids})

    # insertar nuevas respuestas
    ins = text("""
      INSERT INTO respuesta (usuario_id, pregunta_id, valor)
      VALUES (:uid, :pid, :val)
    """)
    for a in payload.respuestas:
        # la BD ya valida 0..3 con CHECK
        db.execute(ins, {"uid": user_id, "pid": a.pregunta_id, "val": a.valor})

    # total del usuario en la ventana
    tot = db.execute(text("""
      SELECT COALESCE(SUM(r.valor),0) AS total
      FROM respuesta r
      JOIN pregunta p ON p.pregunta_id = r.pregunta_id
      JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
      WHERE r.usuario_id = :uid
        AND c.cuestionario_id = :cid
        AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
    """), {"uid": user_id, "cid": cuestionario_id}).scalar_one()

    # riesgo según rangos
    risk = db.execute(text("""
      SELECT r.riesgo_id, r.color
      FROM nivel_riesgo r
      WHERE r.cuestionario_id = :cid
        AND :total BETWEEN r.rango_min AND r.rango_max
      ORDER BY r.rango_min DESC
      LIMIT 1
    """), {"cid": cuestionario_id, "total": int(tot)}).mappings().first()

    # ¿completado? (#respuestas == #preguntas) en la ventana
    cmp_row = db.execute(text("""
      WITH cnt_p AS (
        SELECT COUNT(*) AS n FROM pregunta WHERE cuestionario_id = :cid
      ),
      cnt_r AS (
        SELECT COUNT(DISTINCT r.pregunta_id) AS n
        FROM respuesta r
        JOIN pregunta p ON p.pregunta_id = r.pregunta_id
        JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
        WHERE r.usuario_id = :uid
          AND c.cuestionario_id = :cid
          AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
      )
      SELECT (cnt_r.n >= cnt_p.n) AS completo
      FROM cnt_p, cnt_r
    """), {"uid": user_id, "cid": cuestionario_id}).scalar_one()

    db.commit()
    return SubmitAnswersOut(
        ok=True,
        cuestionario_id=cuestionario_id,
        total=int(tot),
        riesgo_id=(risk["riesgo_id"] if risk else None),
        riesgo_color=(risk["color"] if risk else None),
        completado=bool(cmp_row)
    )
