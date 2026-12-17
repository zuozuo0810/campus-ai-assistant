from app.utils.jwt import decode_access_token
from app.database import session_local
from app.commmon.exceptions import BusinessException
from app.models.user import User


def _resolve_user_id(authorization: str | None) -> int:
    """解析 Authorization 头里的 Token，拿到用户ID（不含角色校验）"""
    if not authorization:
        raise BusinessException(message="缺少 Authorization", code=401)

    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token.split(" ", 1)[1].strip()
    if not token:
        raise BusinessException(message="缺少登录凭证", code=401)

    try:
        payload = decode_access_token(token)
    except Exception:
        raise BusinessException(message="Invalid or expired token", code=401)

    user_id = payload.get("user_id")
    if user_id is None:
        raise BusinessException(message="Invalid token payload", code=401)

    db = session_local()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or str(user.status) != "1":
            raise BusinessException(message="User not found", code=401)
        return user_id
    finally:
        db.close()


def user_id_from_authorization(authorization: str | None) -> int:
    """解析 Authorization 头里的 Token，拿到用户ID"""
    return _resolve_user_id(authorization)


def admin_id_from_authorization(authorization: str | None) -> int:
    """解析 Authorization 头里的 Token，并校验当前用户是管理员，返回管理员用户ID"""
    user_id = _resolve_user_id(authorization)
    db = session_local()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.role != "admin":
            raise BusinessException(message="仅管理员可执行此操作", code=403)
        return user_id
    finally:
        db.close()