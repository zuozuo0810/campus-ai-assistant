from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserResponse
from app.schemas.auth import LoginRequest
from app.schemas.auth import LoginResponse, RegisterRequest
from app.utils.password import verify_password, hash_password
from app.utils.jwt import create_access_token
from app.commmon.exceptions import BusinessException


def login(db: Session, data: LoginRequest):
    # 根据用户账号查询数据库
    user = db.query(User).filter(User.username == data.username).first()

    # 判断账号和密码是否正确
    if not user or not verify_password(data.password, user.password):
        raise BusinessException(message="账号或密码错误")

    # 验证账号的状态
    if str(user.status) != "1":
        raise BusinessException(message="账号被禁用")

    # 创建token
    token = create_access_token(user.id)

    return LoginResponse(token=token, user=UserResponse.model_validate(user))


def register(db: Session, data: RegisterRequest):

    # 密码强度校验
    if len(data.password) < 6:
        raise BusinessException(message="密码长度不能少于6位")
    if len(data.password) > 20:
        raise BusinessException(message="密码长度不能超过20位")

    user = db.query(User).filter(User.username == data.username).first()
    if user:
        raise BusinessException(message="账号已存在")
    user_model = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role="student",
        status=1
    )
    db.add(user_model)
    db.commit()
    db.refresh(user_model)
