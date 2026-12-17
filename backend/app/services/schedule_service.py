from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.commmon.exceptions import BusinessException
from app.commmon.response import PageResponse
from app.models.course import Course
from app.models.schedule import Schedule
from app.models.user import User
from app.schemas.schedule import (
    ScheduleCreateRequest, ScheduleResponse, ScheduleUpdateRequest,
    MyScheduleCreateRequest, MyScheduleUpdateRequest,
)

WEEKDAY_TEXT = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}


def _weekday_text(weekday: int) -> str:
    return WEEKDAY_TEXT.get(weekday, f"周{weekday}")


def _to_response(
    row: Schedule,
    username: str | None = None,
    user_name: str | None = None,
    course_name: str | None = None,
) -> ScheduleResponse:
    """把课表行 + 联表字段组装成响应。"""
    return ScheduleResponse(
        id=row.id,
        user_id=row.user_id,
        username=username,
        real_name=user_name,
        weekday=row.weekday,
        weekday_text=_weekday_text(row.weekday),
        period=row.period,
        start_time=row.start_time,
        end_time=row.end_time,
        course_id=row.course_id,
        course_name=course_name or row.course_name,
        location=row.location,
    )


def _base_query(db: Session, user_id=None, weekday=None):
    query = (
        db.query(Schedule, User.username, User.name, Course.name)
        .join(User, Schedule.user_id == User.id)
        .outerjoin(Course, Schedule.course_id == Course.id)
    )
    if user_id is not None:
        query = query.filter(Schedule.user_id == user_id)
    if weekday is not None:
        query = query.filter(Schedule.weekday == weekday)
    return query


def list_page_schedules(
    db: Session,
    user_id: int | None = None,
    weekday: int | None = None,
    page: int = 1,
    page_size: int = 10,
) -> PageResponse:
    """分页查询课表列表（联表带出账号、姓名、课程名）"""
    query = (
        db.query(Schedule, User.username, User.name, Course.name)
        .join(User, Schedule.user_id == User.id)
        .outerjoin(Course, Schedule.course_id == Course.id)
    )

    if user_id is not None:
        query = query.filter(Schedule.user_id == user_id)
    if weekday is not None:
        query = query.filter(Schedule.weekday == weekday)

    total = query.count()

    rows = (
        query.order_by(Schedule.weekday.asc(), Schedule.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        _to_response(s, username=uname, user_name=real_name, course_name=cname)
        for s, uname, real_name, cname in rows
    ]

    return PageResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )


def list_schedules(
    db: Session,
    user_id: int | None = None,
    weekday: int | None = None,
) -> list[ScheduleResponse]:
    """查询全部课表列表"""
    rows = _base_query(db, user_id, weekday).order_by(Schedule.weekday.asc(), Schedule.id.asc()).all()
    return [
        _to_response(row=row, username=username, user_name=user_name, course_name=cname)
        for row, username, user_name, cname in rows
    ]


def list_schedules_as_dict(
    db: Session,
    user_id: int | None = None,
    weekday: int | None = None,
) -> list[dict]:
    """查询全部课表列表，返回字典列表，供 MCP 工具使用"""
    rows = list_schedules(db, user_id=user_id, weekday=weekday)
    return [
        {
            "weekday": item.weekday,
            "weekday_text": item.weekday_text,
            "period": item.period,
            "start_time": item.start_time or "",
            "end_time": item.end_time or "",
            "course_id": item.course_id,
            "course_name": item.course_name,
            "location": item.location or "",
        }
        for item in rows
    ]


def create_schedule(db: Session, data: ScheduleCreateRequest) -> ScheduleResponse:
    """管理员新增课表"""
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")
    if getattr(user, "role", None) != "student":
        raise BusinessException(message="只能给学生安排课表")

    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise BusinessException(message="课程不存在")

    conflict = (
        db.query(Schedule)
        .filter(
            Schedule.user_id == data.user_id,
            Schedule.weekday == data.weekday,
            Schedule.period == data.period,
        )
        .first()
    )
    if conflict:
        raise BusinessException(
            message=f"{_weekday_text(data.weekday)} {data.period} 该学生已有课程安排"
        )

    row = Schedule(
        user_id=data.user_id,
        weekday=data.weekday,
        period=data.period,
        start_time=data.start_time,
        course_id=data.course_id,
        location=data.location,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="排课冲突，该时段可能已有课程")

    db.refresh(row)

    return _to_response(
        row=row,
        username=user.username,
        user_name=user.name,
        course_name=course.name,
    )


def update_schedule(
    db: Session, schedule_id: int, data: ScheduleUpdateRequest
) -> ScheduleResponse:
    """更新课表"""
    row = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not row:
        raise BusinessException(message="课表不存在")

    payload = data.model_dump(exclude_unset=True)

    user_id = payload.get("user_id", row.user_id)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")
    if getattr(user, "role", None) != "student":
        raise BusinessException(message="只能给学生安排课表")

    course_id = payload.get("course_id", row.course_id)
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise BusinessException(message="课程不存在")

    for field, value in payload.items():
        setattr(row, field, value)

    conflict = (
        db.query(Schedule)
        .filter(
            Schedule.user_id == row.user_id,
            Schedule.weekday == row.weekday,
            Schedule.period == row.period,
            Schedule.id != schedule_id,
        )
        .first()
    )
    if conflict:
        db.rollback()
        raise BusinessException(
            message=f"{_weekday_text(row.weekday)} {row.period} 该学生已有课程安排"
        )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="排课冲突，该时段可能已有课程")

    db.refresh(row)

    return _to_response(
        row=row,
        username=user.username,
        user_name=user.name,
        course_name=course.name,
    )


def delete_schedule(db: Session, schedule_id: int) -> None:
    """删除课表"""
    row = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not row:
        raise BusinessException(message="课表不存在")

    db.delete(row)
    db.commit()


# ============ 学生自助录入 ============

def _check_conflict(
    db: Session, user_id: int, weekday: int, period: str, exclude_id: int | None = None
) -> None:
    """检查同一学生同一星期同一节次是否已排课"""
    q = db.query(Schedule).filter(
        Schedule.user_id == user_id,
        Schedule.weekday == weekday,
        Schedule.period == period,
    )
    if exclude_id is not None:
        q = q.filter(Schedule.id != exclude_id)
    if q.first():
        raise BusinessException(
            message=f"{_weekday_text(weekday)} {period} 你已有课程安排"
        )


def create_my_schedule(
    db: Session, user_id: int, data: MyScheduleCreateRequest
) -> ScheduleResponse:
    """学生自助新增自己的课表（课程名自由填写）"""
    _check_conflict(db, user_id, data.weekday, data.period)

    row = Schedule(
        user_id=user_id,
        weekday=data.weekday,
        period=data.period,
        start_time=data.start_time,
        end_time=data.end_time,
        course_id=None,
        course_name=data.course_name,
        location=data.location,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="排课冲突，该时段可能已有课程")

    db.refresh(row)
    user = db.query(User).filter(User.id == user_id).first()
    return _to_response(
        row=row,
        username=user.username if user else None,
        user_name=user.name if user else None,
        course_name=row.course_name,
    )


def batch_create_my_schedules(
    db: Session, user_id: int, items: list[MyScheduleCreateRequest]
) -> list[ScheduleResponse]:
    """学生自助批量新增课表（拍照识别确认后保存）"""
    created = []
    for data in items:
        _check_conflict(db, user_id, data.weekday, data.period)
        row = Schedule(
            user_id=user_id,
            weekday=data.weekday,
            period=data.period,
            start_time=data.start_time,
            end_time=data.end_time,
            course_id=None,
            course_name=data.course_name,
            location=data.location,
        )
        db.add(row)
        created.append(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="排课冲突，部分时段可能已有课程")
    for row in created:
        db.refresh(row)
    return [
        _to_response(row=row, course_name=row.course_name) for row in created
    ]


def update_my_schedule(
    db: Session, user_id: int, schedule_id: int, data: MyScheduleUpdateRequest
) -> ScheduleResponse:
    """学生自助更新自己的课表"""
    row = (
        db.query(Schedule)
        .filter(Schedule.id == schedule_id, Schedule.user_id == user_id)
        .first()
    )
    if not row:
        raise BusinessException(message="课表不存在或无权操作")

    payload = data.model_dump(exclude_unset=True)

    new_weekday = payload.get("weekday", row.weekday)
    new_period = payload.get("period", row.period)
    _check_conflict(db, user_id, new_weekday, new_period, exclude_id=schedule_id)

    for field, value in payload.items():
        setattr(row, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="排课冲突，该时段可能已有课程")

    db.refresh(row)
    return _to_response(row=row, course_name=row.course_name)


def delete_my_schedule(db: Session, user_id: int, schedule_id: int) -> None:
    """学生自助删除自己的课表"""
    row = (
        db.query(Schedule)
        .filter(Schedule.id == schedule_id, Schedule.user_id == user_id)
        .first()
    )
    if not row:
        raise BusinessException(message="课表不存在或无权操作")
    db.delete(row)
    db.commit()
