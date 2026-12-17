from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.models.equipment import FitnessEquipment
from app.models.user import User
from app.schemas.equipment import FitnessEquipmentCreateRequest, FitnessEquipmentUpdateRequest
from app.dependence.auth import get_current_admin, get_current_user
from app.services import equipment_service

router = APIRouter(prefix="/equipments", tags=["健身器材管理"])


@router.get("/list")
def get_fitness_equipment_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    keywords: str | None = Query(None, description="名称或型号关键字"),
    gym_id: int | None = Query(None, description="按健身房筛选"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ResponseModel.success(
        data=equipment_service.get_fitness_equipment_page_list(db, page, page_size, keywords, gym_id)
    )


@router.post("")
def create_fitness_equipment(data: FitnessEquipmentCreateRequest,
                     admin: User = Depends(get_current_admin),
                     db: Session = Depends(get_db)):
    return ResponseModel.success(
        message="新增成功",
        data=equipment_service.create_fitness_equipment(db, data),
    )


@router.put("/{equipment_id}")
def update_fitness_equipment(equipment_id: int,
                     data: FitnessEquipmentUpdateRequest,
                     admin: User = Depends(get_current_admin),
                     db: Session = Depends(get_db)):
    return ResponseModel.success(
        message="保存成功",
        data=equipment_service.update_fitness_equipment(db, equipment_id, data),
    )


@router.delete("/{equipment_id}")
def delete_fitness_equipment(equipment_id: int,
                     admin: User = Depends(get_current_admin),
                     db: Session = Depends(get_db)):
    equipment_service.delete_fitness_equipment(db, equipment_id)
    return ResponseModel.success(message="删除成功")
