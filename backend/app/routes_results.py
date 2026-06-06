# app/routes_results.py
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from datetime import date
from io import StringIO, BytesIO
import csv
from typing import Optional
from openpyxl import Workbook

from .database import get_db
from .security import get_current_user_id, require_roles
from .schemas_results import UserResultsOut, OverviewOut
from .services_results import get_user_series, get_overview, export_overview_rows

router = APIRouter(prefix="/results", tags=["results"])

# ---------- PERSONALES (Empleado) ----------
@router.get("/user", response_model=UserResultsOut)
def results_for_me(
    tipo: Optional[str] = Query(default=None, description="PHQ-9|GAD-7|PSS|BURNOUT"),
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return get_user_series(db, user_id, tipo=tipo, desde=desde, hasta=hasta)

# ---------- OVERVIEW (RRHH) ----------
@router.get("/overview", response_model=OverviewOut, dependencies=[Depends(require_roles("RRHH"))])
def overview(
    tipo: Optional[str] = Query(default=None),
    departamento_id: Optional[int] = Query(default=None),
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    db: Session = Depends(get_db),
):
    # get_overview YA retorna 'desde' y 'hasta' como strings (ver services_results)
    return get_overview(db, tipo=tipo, departamento_id=departamento_id, desde=desde, hasta=hasta)

# ---------- EXPORT CSV ----------
@router.get("/overview/export.csv", dependencies=[Depends(require_roles("RRHH", "Admin"))])
def export_csv(
    tipo: Optional[str] = None,
    departamento_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    db: Session = Depends(get_db),
):
    rows = export_overview_rows(db, tipo, departamento_id, desde, hasta)
    buff = StringIO()
    w = csv.writer(buff)
    w.writerow(["Departamento", "UsuarioID", "CuestionarioID", "Tipo", "Fecha", "Total", "Color"])
    for r in rows:
        w.writerow([r.departamento, r.usuario_id, r.cuestionario_id, r.tipo, r.fecha, r.total, r.riesgo_color or ""])
    content = buff.getvalue().encode("utf-8")
    headers = {"Content-Disposition": 'attachment; filename="overview.csv"'}
    return Response(content, media_type="text/csv; charset=utf-8", headers=headers)

# ---------- EXPORT XLSX ----------
@router.get("/overview/export.xlsx", dependencies=[Depends(require_roles("RRHH", "Admin"))])
def export_xlsx(
    tipo: Optional[str] = None,
    departamento_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    db: Session = Depends(get_db),
):
    rows = export_overview_rows(db, tipo, departamento_id, desde, hasta)
    wb = Workbook()
    ws = wb.active
    ws.title = "Overview"
    ws.append(["Departamento", "UsuarioID", "CuestionarioID", "Tipo", "Fecha", "Total", "Color"])
    for r in rows:
        ws.append([r.departamento, r.usuario_id, r.cuestionario_id, r.tipo, r.fecha, r.total, r.riesgo_color or ""])
    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    headers = {"Content-Disposition": 'attachment; filename="overview.xlsx"'}
    return Response(bio.read(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)
