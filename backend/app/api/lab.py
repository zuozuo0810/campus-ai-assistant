from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from fastapi import APIRouter, Depends, Query, HTTPException
from app.database import get_db
from app.models.lab import Gym
from app.models.user import User
from app.schemas.lab import GymCreateRequest, GymResponse, GymUpdateRequest
from app.dependence.auth import get_current_admin, get_current_user
from app.services import lab_service

router = APIRouter(prefix="/labs", tags=["健身房管理"])


@router.get("/list")
def get_gym_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    keywords: str | None = Query(None, description="名称或描述关键字"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ResponseModel.success(
        data=lab_service.get_gym_page_list(db, page, page_size, keywords)
    )


@router.get("/{gym_id}")
def get_gym_by_id(gym_id: int,
                  user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """根据 ID 获取单个健身房详情"""
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="健身房不存在")
    return ResponseModel.success(data=GymResponse.model_validate(gym))


@router.post("")
def create_gym(data: GymCreateRequest,
               admin: User = Depends(get_current_admin),
               db: Session = Depends(get_db)):
    return ResponseModel.success(
        message="新增成功",
        data=lab_service.create_gym(db, data),
    )


@router.put("/{gym_id}")
def update_gym(gym_id: int,
               data: GymUpdateRequest,
               admin: User = Depends(get_current_admin),
               db: Session = Depends(get_db)):
    return ResponseModel.success(
        message="保存成功",
        data=lab_service.update_gym(db, gym_id, data),
    )


@router.delete("/{gym_id}")
def delete_gym(gym_id: int,
               admin: User = Depends(get_current_admin),
               db: Session = Depends(get_db)):
    lab_service.delete_gym(db, gym_id)
    return ResponseModel.success(message="删除成功")
