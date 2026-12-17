from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_user
from app.models.user import User
from app.schemas.goal import (
    GoalCreateRequest, GoalUpdateRequest,
    TaskCreateRequest, TaskUpdateRequest,
)
from app.services import goal_service

router = APIRouter(tags=["目标与每日任务"])


# ============ 目标 ============

@router.get("/goals")
def list_goals(
    status: int | None = Query(default=None, description="状态筛选"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = goal_service.list_goals(db, user.id, status)
    return ResponseModel.success(data=data)


@router.post("/goals")
def create_goal(
    data: GoalCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = goal_service.create_goal(db, user.id, data)
    return ResponseModel.success(data=goal, message="创建成功")


@router.put("/goals/{goal_id}")
def update_goal(
    goal_id: int,
    data: GoalUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = goal_service.update_goal(db, user.id, goal_id, data)
    return ResponseModel.success(data=goal, message="保存成功")


@router.delete("/goals/{goal_id}")
def delete_goal(
    goal_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal_service.delete_goal(db, user.id, goal_id)
    return ResponseModel.success(message="删除成功")


# ============ 每日任务 ============

@router.get("/tasks")
def list_tasks(
    task_date: str | None = Query(default=None, description="日期 YYYY-MM-DD"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = goal_service.list_tasks(db, user.id, task_date)
    return ResponseModel.success(data=data)


@router.post("/tasks")
def create_task(
    data: TaskCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = goal_service.create_task(db, user.id, data)
    return ResponseModel.success(data=task, message="创建成功")


@router.put("/tasks/{task_id}")
def update_task(
    task_id: int,
    data: TaskUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = goal_service.update_task(db, user.id, task_id, data)
    return ResponseModel.success(data=task, message="保存成功")


@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal_service.delete_task(db, user.id, task_id)
    return ResponseModel.success(message="删除成功")
