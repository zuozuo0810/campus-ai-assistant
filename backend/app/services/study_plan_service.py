from sqlalchemy.orm import Session
from app.commmon.exceptions import BusinessException
from app.commmon.response import PageResponse
from app.models.study_plan import StudyPlan
from app.models.user import User
from app.schemas.study_plan import StudyPlanCreateRequest, StudyPlanResponse, StudyPlanUpdateRequest

def list_page_plans(
    db: Session, user_id: int, page: int = 1, page_size: int = 10
) -> PageResponse:
    """查询学习计划分页列表"""
    # 1. 基础查询：只查该用户的计划
    query = db.query(StudyPlan).filter(StudyPlan.user_id == user_id)

    # 2. 先算总数（必须在 offset/limit 前）
    total = query.count()

    # 3. 排序 + 分页
    rows = (
        query.order_by(StudyPlan.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # 4. 组装响应
    items = [StudyPlanResponse.model_validate(r) for r in rows]

    return PageResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )

def create_study_plan(
    db: Session, current_user: User, data: StudyPlanCreateRequest
) -> StudyPlanResponse:
    """创建学习计划（每人可创建多份）"""
    content = (data.content or "").strip()
    if not content:
        raise BusinessException(message="请输入学习计划内容")
    if len(content) > 2000:
        raise BusinessException(message="计划内容不能超过2000字")

    row = StudyPlan(user_id=current_user.id, content=content)
    db.add(row)
    db.commit()
    db.refresh(row)

    return StudyPlanResponse.model_validate(row)


def update_study_plan(
    db: Session, current_user: User, plan_id: int, data: StudyPlanUpdateRequest
) -> StudyPlanResponse:
    """更新学习计划（只能修改自己的）"""
    row = (
        db.query(StudyPlan)
        .filter(StudyPlan.id == plan_id, StudyPlan.user_id == current_user.id)
        .first()
    )
    if not row:
        raise BusinessException(message="学习计划不存在或无权限修改")

    content = (data.content or "").strip()
    if not content:
        raise BusinessException(message="请输入学习计划内容")
    if len(content) > 2000:
        raise BusinessException(message="计划内容不能超过2000字")

    row.content = content
    db.commit()
    db.refresh(row)

    return StudyPlanResponse.model_validate(row)


def delete_study_plan(
    db: Session, current_user: User, plan_id: int
) -> None:
    """删除学习计划（只能删除自己的）"""
    row = (
        db.query(StudyPlan)
        .filter(
            StudyPlan.id == plan_id,
            StudyPlan.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise BusinessException(message="学习计划不存在或无权限删除")

    db.delete(row)
    db.commit()