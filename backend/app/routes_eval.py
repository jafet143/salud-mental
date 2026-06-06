from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .security import get_current_user_id
from . import services_eval as svc
from .schemas_eval import EvaluationCard, EvaluationDetail, SubmitAnswersIn, SubmitAnswersOut

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

@router.get("/pending", response_model=list[EvaluationCard])
def get_pending(db: Session = Depends(get_db),
                user_id: int = Depends(get_current_user_id)):
    return svc.list_pending(db, user_id)

@router.get("/{cuestionario_id}", response_model=EvaluationDetail)
def get_detail(cuestionario_id: int,
               db: Session = Depends(get_db),
               user_id: int = Depends(get_current_user_id)):
    data = svc.get_evaluation(db, user_id, cuestionario_id)
    if not data:
        raise HTTPException(status_code=404, detail="Cuestionario no encontrado")
    return data

@router.post("/{cuestionario_id}/answers", response_model=SubmitAnswersOut)
def submit_answers(cuestionario_id: int, payload: SubmitAnswersIn,
                   db: Session = Depends(get_db),
                   user_id: int = Depends(get_current_user_id)):
    try:
        return svc.submit_answers(db, user_id, cuestionario_id, payload)
    except RuntimeError as e:
        msg = str(e)
        if msg == "WINDOW_CLOSED":
            raise HTTPException(status_code=400, detail="Fuera de la ventana de vigencia.")
        if msg == "ALREADY_COMPLETED":
            raise HTTPException(status_code=409, detail="Ya completaste esta evaluación en esta vigencia.")
        raise
