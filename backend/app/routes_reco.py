# app/routes_reco.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .database import get_db
from .security import get_current_user_id
from .schemas_reco import RecommendationItem
from .services_reco import list_recommendations, list_recommendations_by_cuestionario

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

@router.get("", response_model=List[RecommendationItem])
def get_recommendations(db: Session = Depends(get_db),
                        user_id: int = Depends(get_current_user_id)):
    return list_recommendations(db, user_id)

@router.get("/{cuestionario_id}", response_model=RecommendationItem)
def get_recommendations_for_one(cuestionario_id: int,
                                db: Session = Depends(get_db),
                                user_id: int = Depends(get_current_user_id)):
    item = list_recommendations_by_cuestionario(db, user_id, cuestionario_id)
    if not item:
        raise HTTPException(status_code=404, detail="Cuestionario no encontrado o sin ventana vigente")
    return item
