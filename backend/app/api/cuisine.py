from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_admin, get_current_user
from app.schemas.cuisine import CuisineCreateRequest, CuisineResponse, CuisineUpdateRequest
from app.models.cuisine import Cuisine
from app.models.user import User
from app.services import cuisine_service

router = APIRouter(prefix="/cuisines", tags=["菜品管理"])


@router.get("")
def list_cuisine(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    keywords: str | None = Query(default=None, description="按名称/原料/描述/窗口/食堂模糊查询"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = cuisine_service.list_cuisines(db, page, page_size, keywords)
    return ResponseModel.success(data=data)


@router.post("")
def create_cuisine(
    body: CuisineCreateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cuisine = cuisine_service.create_cuisines(db, body)
    return ResponseModel.success(data=cuisine)


@router.put("/{cuisine_id}")
def update_cuisine(
    cuisine_id: int,
    body: CuisineUpdateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cuisine = cuisine_service.update_cuisines(db, cuisine_id, body)
    return ResponseModel.success(data=cuisine)


@router.get("/{cuisine_id}")
def get_cuisine(
    cuisine_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cuisine = db.query(Cuisine).filter(Cuisine.id == cuisine_id).first()
    if not cuisine:
        raise HTTPException(status_code=404, detail="菜品不存在")
    return ResponseModel.success(data=CuisineResponse.model_validate(cuisine))


@router.delete("/{cuisine_id}")
def delete_cuisine(
    cuisine_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cuisine_service.delete_cuisines(db, cuisine_id)
    return ResponseModel.success()
