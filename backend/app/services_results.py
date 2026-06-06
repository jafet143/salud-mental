# app/services_results.py
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import date

from .schemas_results import (
    UserResultsOut, SeriesByForm, Point, ExportRow
)

# --------- PERSONALES (Empleado) ---------
def get_user_series(
    db: Session,
    usuario_id: int,
    tipo: Optional[str] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
) -> UserResultsOut:
    q = text("""
    WITH base AS (
      SELECT
        u.usuario_id,
        c.cuestionario_id,
        c.tipo,
        c.nombrediagnostico AS nombre_diagnostico,
        r.fecha_respuesta::date AS f,
        SUM(r.valor) AS total,
        COUNT(DISTINCT p.pregunta_id) AS n_resp,
        (SELECT COUNT(*) FROM pregunta WHERE cuestionario_id = c.cuestionario_id) AS n_preg
      FROM respuesta r
      JOIN pregunta p ON p.pregunta_id = r.pregunta_id
      JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
      JOIN usuario u ON u.usuario_id = r.usuario_id
      WHERE r.usuario_id = :uid
        AND (:tipo IS NULL OR c.tipo = :tipo)
        AND (:desde IS NULL OR r.fecha_respuesta::date >= :desde)
        AND (:hasta IS NULL OR r.fecha_respuesta::date <= :hasta)
      GROUP BY u.usuario_id, c.cuestionario_id, c.tipo, c.nombrediagnostico, f
    ),
    completos AS (
      SELECT b.*, (b.n_resp >= b.n_preg) AS completado
      FROM base b
    ),
    con_color AS (
      SELECT
        cpl.usuario_id, cpl.cuestionario_id, cpl.tipo, cpl.nombre_diagnostico, cpl.f, cpl.total, cpl.completado,
        (SELECT nr.color
         FROM nivel_riesgo nr
         WHERE nr.cuestionario_id = cpl.cuestionario_id
           AND cpl.total BETWEEN nr.rango_min AND nr.rango_max
         ORDER BY nr.rango_min DESC
         LIMIT 1) AS riesgo_color
      FROM completos cpl
    )
    SELECT * FROM con_color
    ORDER BY tipo, f
    """)
    rows = db.execute(q, {"uid": usuario_id, "tipo": tipo, "desde": desde, "hasta": hasta}).mappings().all()

    series: Dict[int, SeriesByForm] = {}
    for r in rows:
        cid = int(r["cuestionario_id"])
        if cid not in series:
            series[cid] = SeriesByForm(
                cuestionario_id=cid,
                tipo=r["tipo"],
                nombre_diagnostico=r.get("nombre_diagnostico"),
                puntos=[],
                ultimo_total=0,
                ultimo_color=None
            )
        pt = Point(
            fecha=str(r["f"]),
            total=int(r["total"]),
            riesgo_color=r.get("riesgo_color"),
            completado=bool(r["completado"])
        )
        series[cid].puntos.append(pt)

    for s in series.values():
        pts = s.puntos
        if not pts:
            continue
        comp = [p for p in pts if p.completado]
        last = comp[-1] if comp else pts[-1]
        s.ultimo_total = last.total
        s.ultimo_color = last.riesgo_color

    return UserResultsOut(usuario_id=usuario_id, series=list(series.values()))

# --------- OVERVIEW (RRHH) ---------
def _to_date(d):
    if d is None:
        return None
    if isinstance(d, date):
        return d
    return date.fromisoformat(str(d)[:10])

def get_overview(
    db: Session,
    tipo: Optional[str] = None,
    departamento_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
) -> Dict[str, Any]:
    desde = _to_date(desde)
    hasta = _to_date(hasta)
    params = {"dep": departamento_id, "tipo": tipo, "desde": desde, "hasta": hasta}

    # ---------- Totales (una fila por persona con su ÚLTIMO COMPLETO en el rango) ----------
    base_sql = text("""
        WITH ppl AS (
          SELECT u.usuario_id, u.departamento_id, d.nombre_departamento AS departamento
          FROM usuario u
          LEFT JOIN departamento d ON d.departamento_id = u.departamento_id
          WHERE (:dep IS NULL OR u.departamento_id = :dep)
        ),
        sessions AS (
          SELECT
            r.usuario_id, c.cuestionario_id, c.tipo,
            r.fecha_respuesta::date AS f,
            SUM(r.valor) AS total,
            COUNT(DISTINCT p.pregunta_id) AS n_resp,
            (SELECT COUNT(*) FROM pregunta WHERE cuestionario_id = c.cuestionario_id) AS n_preg
          FROM respuesta r
          JOIN pregunta p      ON p.pregunta_id = r.pregunta_id
          JOIN cuestionario c  ON c.cuestionario_id = p.cuestionario_id
          JOIN ppl             ON ppl.usuario_id = r.usuario_id
          WHERE (:tipo  IS NULL OR c.tipo = :tipo)
            AND (:desde IS NULL OR r.fecha_respuesta::date >= :desde)
            AND (:hasta IS NULL OR r.fecha_respuesta::date <= :hasta)
          GROUP BY r.usuario_id, c.cuestionario_id, c.tipo, f
        ),
        -- ÚLTIMA sesión COMPLETA (por usuario) en el rango
        latest_completed AS (
          SELECT DISTINCT ON (usuario_id)
                 usuario_id, total, cuestionario_id, tipo
          FROM sessions
          WHERE n_resp >= n_preg
          ORDER BY usuario_id, f DESC
        ),
        color_by_user AS (
          SELECT
            lc.usuario_id,
            (SELECT nr.color
             FROM nivel_riesgo nr
             WHERE nr.cuestionario_id = lc.cuestionario_id
               AND lc.total BETWEEN nr.rango_min AND nr.rango_max
             ORDER BY nr.rango_min DESC
             LIMIT 1) AS color
          FROM latest_completed lc
        ),
        joined AS (
          SELECT ppl.usuario_id, ppl.departamento_id, ppl.departamento, cbu.color
          FROM ppl
          LEFT JOIN color_by_user cbu ON cbu.usuario_id = ppl.usuario_id
        )
        SELECT
          (SELECT COUNT(*) FROM ppl) AS total_personas,
          (SELECT COUNT(*) FROM latest_completed) AS con_respuestas,   -- usuarios con algún completo
          (SELECT COUNT(*) FROM joined WHERE color ILIKE 'verde%%')    AS verde,
          (SELECT COUNT(*) FROM joined WHERE color ILIKE 'amarillo%%') AS amarillo,
          (SELECT COUNT(*) FROM joined WHERE color ILIKE 'rojo%%')     AS rojo;
    """)

    # ---------- Por departamento (con último COMPLETO en el rango) ----------
    dep_sql = text("""
        WITH ppl AS (
          SELECT u.usuario_id, u.departamento_id, d.nombre_departamento AS departamento
          FROM usuario u
          LEFT JOIN departamento d ON d.departamento_id = u.departamento_id
          WHERE (:dep IS NULL OR u.departamento_id = :dep)
        ),
        sessions AS (
          SELECT
            r.usuario_id, c.cuestionario_id, r.fecha_respuesta::date AS f,
            SUM(r.valor) AS total,
            COUNT(DISTINCT p.pregunta_id) AS n_resp,
            (SELECT COUNT(*) FROM pregunta WHERE cuestionario_id = c.cuestionario_id) AS n_preg
          FROM respuesta r
          JOIN pregunta p      ON p.pregunta_id = r.pregunta_id
          JOIN cuestionario c  ON c.cuestionario_id = p.cuestionario_id
          JOIN ppl             ON ppl.usuario_id = r.usuario_id
          WHERE (:tipo  IS NULL OR c.tipo = :tipo)
            AND (:desde IS NULL OR r.fecha_respuesta::date >= :desde)
            AND (:hasta IS NULL OR r.fecha_respuesta::date <= :hasta)
          GROUP BY r.usuario_id, c.cuestionario_id, r.fecha_respuesta::date
        ),
        latest_completed AS (
          SELECT DISTINCT ON (usuario_id)
                 usuario_id, total, cuestionario_id
          FROM sessions
          WHERE n_resp >= n_preg
          ORDER BY usuario_id, f DESC
        ),
        color_by_user AS (
          SELECT
            lc.usuario_id,
            (SELECT nr.color
             FROM nivel_riesgo nr
             WHERE nr.cuestionario_id = lc.cuestionario_id
               AND lc.total BETWEEN nr.rango_min AND nr.rango_max
             ORDER BY nr.rango_min DESC
             LIMIT 1) AS color
          FROM latest_completed lc
        ),
        joined AS (
          SELECT ppl.usuario_id, ppl.departamento_id, ppl.departamento, cbu.color
          FROM ppl
          LEFT JOIN color_by_user cbu ON cbu.usuario_id = ppl.usuario_id
        )
        SELECT
          departamento_id,
          departamento,
          COUNT(*)                                            AS personas,
          COUNT(*) FILTER (WHERE color ILIKE 'verde%%')      AS verde,
          COUNT(*) FILTER (WHERE color ILIKE 'amarillo%%')   AS amarillo,
          COUNT(*) FILTER (WHERE color ILIKE 'rojo%%')       AS rojo,
          COUNT(*) FILTER (WHERE color IS NULL)              AS sin_datos
        FROM joined
        GROUP BY departamento_id, departamento
        ORDER BY departamento;
    """)

    # ---------- Tendencia (promedio diario de TODAS las sesiones completas) ----------
    trend_sql = text("""
        WITH ppl AS (
          SELECT u.usuario_id
          FROM usuario u
          WHERE (:dep IS NULL OR u.departamento_id = :dep)
        ),
        sessions AS (
          SELECT
            r.usuario_id,
            r.fecha_respuesta::date AS f,
            SUM(r.valor) AS total,
            COUNT(DISTINCT p.pregunta_id) AS n_resp,
            (SELECT COUNT(*) FROM pregunta WHERE cuestionario_id = c.cuestionario_id) AS n_preg
          FROM respuesta r
          JOIN pregunta p      ON p.pregunta_id = r.pregunta_id
          JOIN cuestionario c  ON c.cuestionario_id = p.cuestionario_id
          JOIN ppl             ON ppl.usuario_id = r.usuario_id
          WHERE (:tipo  IS NULL OR c.tipo = :tipo)
            AND (:desde IS NULL OR r.fecha_respuesta::date >= :desde)
            AND (:hasta IS NULL OR r.fecha_respuesta::date <= :hasta)
          GROUP BY r.usuario_id, c.cuestionario_id, r.fecha_respuesta::date
        )
        SELECT f AS fecha, AVG(total)::numeric(10,2) AS promedio
        FROM sessions
        WHERE n_resp >= n_preg
        GROUP BY f
        ORDER BY f;
    """)

    tot = db.execute(base_sql, params).mappings().first() or {}
    dep = db.execute(dep_sql,  params).mappings().all()
    trn = db.execute(trend_sql, params).mappings().all()

    desde_str = desde.isoformat() if isinstance(desde, date) else (str(desde) if desde else None)
    hasta_str = hasta.isoformat() if isinstance(hasta, date) else (str(hasta) if hasta else None)

    return {
        "filtro_tipo": tipo,
        "desde": desde_str,
        "hasta": hasta_str,
        "totales": {
            "total_personas": int(tot.get("total_personas", 0)),
            "con_respuestas": int(tot.get("con_respuestas", 0)),
            "verde": int(tot.get("verde", 0)),
            "amarillo": int(tot.get("amarillo", 0)),
            "rojo": int(tot.get("rojo", 0)),
        },
        "por_departamento": [
            {
                "departamento_id": int(x["departamento_id"]) if x["departamento_id"] is not None else None,
                "departamento": x["departamento"],
                "personas": int(x["personas"]),
                "verde": int(x["verde"]),
                "amarillo": int(x["amarillo"]),
                "rojo": int(x["rojo"]),
                "sin_datos": int(x["sin_datos"]),
            } for x in dep
        ],
        "series_trend": [
            {"fecha": str(x["fecha"]), "promedio": float(x["promedio"])} for x in trn
        ],
    }

# --------- EXPORT ---------
def export_overview_rows(
    db: Session,
    tipo: Optional[str] = None,
    departamento_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
) -> List[ExportRow]:
    q = text("""
    WITH sessions AS (
      SELECT
        u.usuario_id,
        d.nombre_departamento AS departamento,
        c.cuestionario_id, c.tipo,
        r.fecha_respuesta::date AS f,
        SUM(r.valor) AS total,
        COUNT(DISTINCT p.pregunta_id) AS n_resp,
        (SELECT COUNT(*) FROM pregunta WHERE cuestionario_id = c.cuestionario_id) AS n_preg
      FROM respuesta r
      JOIN usuario u ON u.usuario_id = r.usuario_id
      LEFT JOIN departamento d ON d.departamento_id = u.departamento_id
      JOIN pregunta p ON p.pregunta_id = r.pregunta_id
      JOIN cuestionario c ON c.cuestionario_id = p.cuestionario_id
      WHERE (:tipo IS NULL OR c.tipo = :tipo)
        AND (:dep IS NULL OR u.departamento_id = :dep)
        AND (:desde IS NULL OR r.fecha_respuesta::date >= :desde)
        AND (:hasta IS NULL OR r.fecha_respuesta::date <= :hasta)
      GROUP BY u.usuario_id, d.nombre_departamento, c.cuestionario_id, c.tipo, f
    )
    SELECT
      s.departamento,
      s.usuario_id,
      s.cuestionario_id,
      s.tipo,
      s.f AS fecha,
      s.total,
      (SELECT nr.color
       FROM nivel_riesgo nr
       WHERE nr.cuestionario_id = s.cuestionario_id
         AND s.total BETWEEN nr.rango_min AND nr.rango_max
       ORDER BY nr.rango_min DESC
       LIMIT 1) AS riesgo_color
    FROM sessions s
    ORDER BY s.departamento NULLS LAST, s.usuario_id, s.tipo, s.f
    """)
    rows = db.execute(q, {"tipo": tipo, "dep": departamento_id, "desde": desde, "hasta": hasta}).mappings().all()

    return [
        ExportRow(
            departamento=r["departamento"] or "Sin departamento",
            usuario_id=int(r["usuario_id"]),
            cuestionario_id=int(r["cuestionario_id"]),
            tipo=r["tipo"],
            fecha=str(r["fecha"]),
            total=int(r["total"]),
            riesgo_color=r["riesgo_color"]
        )
        for r in rows
    ]
