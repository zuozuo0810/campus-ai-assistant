from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.course import Course
from app.schemas.course import CourseCreateRequest, CourseResponse,CourseUpdateRequest
from app.commmon.exceptions import BusinessException
from sqlalchemy.exc import IntegrityError

def list_courses(db: Session, page: int = 1, page_size: int = 10, keywords: str | None = None):
    """课程的分页列表"""
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10

    query = db.query(Course)
    if keywords and keywords.strip():
        kw = f"%{keywords.strip()}%"
        query = query.filter(
            or_(
                Course.name.ilike(kw),
                Course.code.ilike(kw),
                Course.description.ilike(kw),
            )
        )

    total = query.count()
    rows = (
        query
        .order_by(Course.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "items": [CourseResponse.model_validate(row) for row in rows],
    }


def create_course(db: Session, data: CourseCreateRequest) -> CourseResponse:
    """新增课程"""
    # 1. 业务校验：编码不能为空（拦截纯空格）
    if not data.code.strip():
        raise BusinessException(message="课程编码必传")

    # 2. 查重：编码不能重复
    exist = db.query(Course).filter(Course.code == data.code.strip()).first()
    if exist:
        raise BusinessException(message="课程编码已存在")

    # 3. 组装 ORM 对象（清洗后入库）
    course = Course(
        name=data.name.strip(),
        code=data.code.strip(),
        description=(data.description or "").strip() or None,
        status=data.status if data.status in (0, 1) else 1,

    )

    # 4. 入库（并发撞唯一索引时兜底）
    db.add(course)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="课程编码已存在")

    db.refresh(course)
    return CourseResponse.model_validate(course)

def update_course(
    db: Session, course_id: int, data: CourseUpdateRequest
) -> CourseResponse:
    """更新课程"""
    # 1. 查课程是否存在
    row = db.query(Course).filter(Course.id == course_id).first()
    if not row:
        raise BusinessException(message="课程不存在")

    # 2. 只取前端实际传了的字段（PATCH 语义）
    payload = data.model_dump(exclude_unset=True)

    # 3. 清洗 name
    if "name" in payload:
        payload["name"] = payload["name"].strip()
        if not payload["name"]:
            raise BusinessException(message="课程名称不能为空")

    # 4. 清洗 code + 查重（排除自己）
    if "code" in payload:
        code = payload["code"].strip()
        if not code:
            raise BusinessException(message="课程编码不能为空")
        conflict = (
            db.query(Course)
            .filter(Course.code == code, Course.id != course_id)
            .first()
        )
        if conflict:
            raise BusinessException(message="课程编号已存在")
        payload["code"] = code          # 直接用上面算好的 code，不用重复 strip

    # 5. 清洗 description（空串归一为 None，兼容 null）
    if "description" in payload:
        desc = payload["description"]
        payload["description"] = desc.strip() or None if desc else None

    # 6. status 合法性兜底（与新增保持一致）
    if "status" in payload and payload["status"] not in (0, 1):
        payload["status"] = 1

    # 7. 把 payload 写回 ORM 对象（这就是你缺的关键几步）
    for field, value in payload.items():
        setattr(row, field, value)

    db.commit()
    db.refresh(row)

    # 8. 返回（注意：变量是 row，不是 course）
    return CourseResponse.model_validate(row)


def delete_course(db: Session, course_id: int):
    """删除课程"""
    row = db.query(Course).filter(Course.id == course_id).first()
    if not row:
        raise BusinessException(message="课程不存在")
    db.delete(row)
    db.commit()