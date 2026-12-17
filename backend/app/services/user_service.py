from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.commmon.exceptions import BusinessException
from app.models.user import User
from app.schemas.user import (
    PasswordUpdateRequest,
    UserAdminUpdateRequest,
    UserCreateRequest,
    UserPageResponse,
    UserResponse,
    UserUpdateRequest,
)
from app.utils.password import hash_password, verify_password

MAX_PAGE_SIZE = 100


def _escape_like(value: str) -> str:
    """转义 LIKE 通配符，防止用户输入的 % 和 _ 被当成通配符"""
    return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def get_user_info(user: User) -> UserResponse:
    return UserResponse.model_validate(user)


def update_user_info(db: Session, user: User, data: UserUpdateRequest):
    user_dict = data.model_dump(exclude_none=True, exclude={"role", "status"})
    for field, value in user_dict.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def update_password(db: Session, user: User, data: PasswordUpdateRequest):
    # 校验原密码：明文在前，数据库哈希在后
    if not verify_password(data.old_password, user.password):
        raise BusinessException(message='原密码错误')

    # 新密码不能和旧密码相同
    if data.old_password == data.new_password:
        raise BusinessException(message='新密码与旧密码不能重复')

    # 新密码哈希后再入库，绝不明文存储
    user.password = hash_password(data.new_password)
    db.commit()
    db.refresh(user)


def get_user_page_list(db: Session, page: int, page_size: int, keywords: str | None = None):
    # 分页参数兜底，防止 page=0 时 offset 为负数导致 SQL 报错
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10
    if page_size > MAX_PAGE_SIZE:
        page_size = MAX_PAGE_SIZE

    query = db.query(User)
    if keywords:
        pattern = f"%{_escape_like(keywords)}%"
        # 账号或姓名任一匹配即可，ilike 忽略大小写
        query = query.filter(
            or_(
                User.username.ilike(pattern, escape='\\'),
                User.name.ilike(pattern, escape='\\'),
            )
        )

    total = query.count()
    items = (
        query
        .order_by(User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return UserPageResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items
    )

def create_user(db: Session, data: UserCreateRequest):
    exist = db.query(User).filter(User.username == data.username).first()
    if exist:
        raise BusinessException(message='账号已存在')
    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name,
        role=data.role,
        email=data.email,
        phone=data.phone,
        avatar=data.avatar,
        university=data.university,
        major=data.major,
        bio=data.bio,
        interests=data.interests,
        hobbies=data.hobbies,
        status=data.status if data.status is not None else 1
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def update_user(db: Session, user_id: int, data: UserAdminUpdateRequest):
    """管理员修改指定用户，允许改角色和状态"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message='用户不存在')

    # 只覆盖请求里真实传了的字段
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


def delete_user(db: Session, user_id: int, current_user: User):
    # 不允许删除自己，防止管理员误操作把自己踢出系统
    if user_id == current_user.id:
        raise BusinessException(message='不能删除当前登录用户')

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message='用户不存在')

    db.delete(user)
    db.commit()

