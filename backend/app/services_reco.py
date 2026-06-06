# app/services_reco.py
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from .schemas_reco import RecommendationItem, RecursoOut

def _score_and_status(db: Session, uid: int, cid: int):
    row = db.execute(text("""
      WITH cnt_p AS (
        SELECT COUNT(*) AS n FROM pregunta WHERE cuestionario_id = :cid
      ),
      cnt_r AS (
        SELECT COUNT(DISTINCT r.pregunta_id) AS n,
               COALESCE(SUM(r.valor),0) AS total
        FROM respuesta r
        JOIN pregunta p ON p.pregunta_id = r.pregunta_id
        JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
        WHERE r.usuario_id = :uid
          AND c.cuestionario_id = :cid
          AND r.fecha_respuesta::date BETWEEN c.fecha_inicio AND c.fecha_fin
      )
      SELECT COALESCE(cnt_r.total,0) AS total,
             (COALESCE(cnt_r.n,0) >= cnt_p.n) AS completado
      FROM cnt_p LEFT JOIN cnt_r ON 1=1
    """), {"uid": uid, "cid": cid}).mappings().first()
    return int(row["total"]), bool(row["completado"])

def _riesgo(db: Session, cid: int, total: int):
    r = db.execute(text("""
      SELECT riesgo_id, color
      FROM nivel_riesgo
      WHERE cuestionario_id = :cid
        AND :total BETWEEN rango_min AND rango_max
      ORDER BY rango_min DESC
      LIMIT 1
    """), {"cid": cid, "total": total}).mappings().first()
    return (int(r["riesgo_id"]), r["color"]) if r else (None, None)

def _recursos(db: Session, riesgo_id: Optional[int]) -> List[RecursoOut]:
    if not riesgo_id:
        return []
    rows = db.execute(text("""
      SELECT r.recurso_id AS id, r.tipo, r.titulo, r.enlace
      FROM recurso r
      JOIN riesgo_recurso rr ON rr.recurso_id = r.recurso_id
      WHERE rr.riesgo_id = :rid
      ORDER BY r.recurso_id
    """), {"rid": riesgo_id}).mappings().all()
    return [RecursoOut(id=int(x["id"]), tipo=x["tipo"], titulo=x["titulo"], enlace=x["enlace"]) for x in rows]

def list_recommendations(db: Session, user_id: int) -> List[RecommendationItem]:
    # trae todos los cuestionarios con ventana (para mostrar aunque no estén completos)
    heads = db.execute(text("""
      SELECT cuestionario_id, tipo, descripcion, fecha_inicio, fecha_fin, nombrediagnostico
      FROM cuestionario
      ORDER BY tipo
    """)).mappings().all()

    out: List[RecommendationItem] = []
    for h in heads:
        cid = int(h["cuestionario_id"])
        total, completado = _score_and_status(db, user_id, cid)
        rid, color = _riesgo(db, cid, total)
        out.append(RecommendationItem(
            cuestionario_id=cid,
            tipo=h["tipo"],
            descripcion=h["descripcion"],
            fecha_inicio=h["fecha_inicio"],
            fecha_fin=h["fecha_fin"],
            total=total,
            completado=completado,
            riesgo_id=rid,
            riesgo_color=color,
            nombrediagnostico=h["nombrediagnostico"],
            recursos=_recursos(db, rid) if completado else []
        ))
    return out

def list_recommendations_by_cuestionario(db: Session, user_id: int, cuestionario_id: int) -> Optional[RecommendationItem]:
    h = db.execute(text("""
      SELECT cuestionario_id, tipo, descripcion, fecha_inicio, fecha_fin, nombrediagnostico
      FROM cuestionario WHERE cuestionario_id = :cid
    """), {"cid": cuestionario_id}).mappings().first()
    if not h:
        return None
    total, completado = _score_and_status(db, user_id, cuestionario_id)
    rid, color = _riesgo(db, cuestionario_id, total)
    return RecommendationItem(
        cuestionario_id=int(h["cuestionario_id"]),
        tipo=h["tipo"],
        descripcion=h["descripcion"],
        fecha_inicio=h["fecha_inicio"],
        fecha_fin=h["fecha_fin"],
        total=total,
        completado=completado,
        riesgo_id=rid,
        riesgo_color=color,
        nombrediagnostico=h["nombrediagnostico"],
        recursos=_recursos(db, rid) if completado else []
    )
