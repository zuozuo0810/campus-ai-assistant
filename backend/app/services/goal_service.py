from datetime import date
from sqlalchemy.orm import Session
from app.commmon.exceptions import BusinessException
from app.models.goal import Goal
from app.models.task import Task
from app.schemas.goal import (
    GoalCreateRequest, GoalUpdateRequest, GoalResponse,
    TaskCreateRequest, TaskUpdateRequest, TaskResponse,
)
from app.services import exp_service


# ============ 目标 ============

def _goal_to_response(g: Goal) -> GoalResponse:
    return GoalResponse(
        id=g.id, user_id=g.user_id, title=g.title, type=g.type,
        description=g.description, target_value=g.target_value,
        deadline=g.deadline, status=g.status,
    )


def list_goals(db: Session, user_id: int, status: int | None = None) -> list[GoalResponse]:
    q = db.query(Goal).filter(Goal.user_id == user_id)
    if status is not None:
        q = q.filter(Goal.status == status)
    rows = q.order_by(Goal.id.desc()).all()
    return [_goal_to_response(g) for g in rows]


def create_goal(db: Session, user_id: int, data: GoalCreateRequest) -> GoalResponse:
    g = Goal(
        user_id=user_id, title=data.title, type=data.type,
        description=data.description, target_value=data.target_value,
        deadline=data.deadline, status=1,
    )
    db.add(g)
    db.commit()
    db.refresh(g)
    return _goal_to_response(g)


def update_goal(db: Session, user_id: int, goal_id: int, data: GoalUpdateRequest) -> GoalResponse:
    g = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()
    if not g:
        raise BusinessException(message="目标不存在")
    old_status = g.status
    payload = data.model_dump(exclude_unset=True)
    for k, v in payload.items():
        setattr(g, k, v)
    db.commit()
    db.refresh(g)
    # 目标完成/取消，对应增减经验：完成 +EXP_GOAL，取消 -EXP_GOAL
    # status: 1进行中 2已完成 0已放弃；从「已完成」退回「进行中/放弃」视为取消
    if old_status == 1 and g.status == 2:
        exp_service.add_exp(db, user_id, exp_service.EXP_GOAL)
    elif old_status == 2 and g.status in (0, 1):
        exp_service.change_exp(db, user_id, -exp_service.EXP_GOAL)
    return _goal_to_response(g)


def delete_goal(db: Session, user_id: int, goal_id: int) -> None:
    g = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()
    if not g:
        raise BusinessException(message="目标不存在")
    db.delete(g)
    db.commit()


# ============ 任务 ============

def _task_to_response(t: Task, goal_title: str | None = None) -> TaskResponse:
    return TaskResponse(
        id=t.id, user_id=t.user_id, goal_id=t.goal_id, goal_title=goal_title,
        task_date=t.task_date, title=t.title, type=t.type,
        time_slot=t.time_slot, duration=t.duration, done=t.done,
    )


def list_tasks(db: Session, user_id: int, task_date: str | None = None) -> list[TaskResponse]:
    q = db.query(Task, Goal.title).outerjoin(Goal, Task.goal_id == Goal.id).filter(Task.user_id == user_id)
    if task_date:
        q = q.filter(Task.task_date == task_date)
    rows = q.order_by(Task.task_date.asc(), Task.id.asc()).all()
    return [_task_to_response(t, gt) for t, gt in rows]


def create_task(db: Session, user_id: int, data: TaskCreateRequest) -> TaskResponse:
    t = Task(
        user_id=user_id, goal_id=data.goal_id, task_date=data.task_date,
        title=data.title, type=data.type, time_slot=data.time_slot,
        duration=data.duration, done=0,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    goal_title = None
    if t.goal_id:
        g = db.query(Goal).filter(Goal.id == t.goal_id).first()
        goal_title = g.title if g else None
    return _task_to_response(t, goal_title)


def update_task(db: Session, user_id: int, task_id: int, data: TaskUpdateRequest) -> TaskResponse:
    t = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not t:
        raise BusinessException(message="任务不存在")
    old_done = t.done
    payload = data.model_dump(exclude_unset=True)
    for k, v in payload.items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    # 任务完成/取消，对应增减经验：完成 +EXP_TASK，取消 -EXP_TASK
    if old_done == 0 and t.done == 1:
        exp_service.add_exp(db, user_id, exp_service.EXP_TASK)
    elif old_done == 1 and t.done == 0:
        exp_service.change_exp(db, user_id, -exp_service.EXP_TASK)
    goal_title = None
    if t.goal_id:
        g = db.query(Goal).filter(Goal.id == t.goal_id).first()
        goal_title = g.title if g else None
    return _task_to_response(t, goal_title)


def delete_task(db: Session, user_id: int, task_id: int) -> None:
    t = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not t:
        raise BusinessException(message="任务不存在")
    db.delete(t)
    db.commit()


# ============ 批量写入（供 AI 生成计划后落库）============

def batch_create_tasks(db: Session, user_id: int, task_date: str, tasks: list[dict]) -> list[TaskResponse]:
    """批量写入任务。tasks: [{goal_id, title, type, time_slot, duration}]"""
    created = []
    for item in tasks:
        t = Task(
            user_id=user_id,
            goal_id=item.get("goal_id"),
            task_date=task_date,
            title=item.get("title", ""),
            type=item.get("type", "study"),
            time_slot=item.get("time_slot"),
            duration=item.get("duration"),
            done=0,
        )
        db.add(t)
        created.append(t)
    db.commit()
    for t in created:
        db.refresh(t)
    return [_task_to_response(t) for t in created]
