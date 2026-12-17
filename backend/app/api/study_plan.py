from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_user
from app.models.user import User
from app.schemas.study_plan import StudyPlanCreateRequest, StudyPlanUpdateRequest
from app.services import study_plan_service

router = APIRouter(prefix="/study_plans", tags=["学习计划"])


@router.get("")
def list_plans(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = study_plan_service.list_page_plans(db, current_user.id, page, page_size)
    return ResponseModel.success(data=data)


@router.post("")
def create_plan(
    body: StudyPlanCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = study_plan_service.create_study_plan(db, current_user, body)
    return ResponseModel.success(data=plan, message="创建成功")


@router.put("/{plan_id}")
def update_plan(
    plan_id: int,
    body: StudyPlanUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = study_plan_service.update_study_plan(db, current_user, plan_id, body)
    return ResponseModel.success(data=plan, message="更新成功")


@router.delete("/{plan_id}")
def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    study_plan_service.delete_study_plan(db, current_user, plan_id)
    return ResponseModel.success(message="删除成功")
