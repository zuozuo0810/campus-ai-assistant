from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status
from app.utils.jwt import decode_access_token
from app.database import get_db
from app.commmon.exceptions import BusinessException
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", scheme_name="JWT", auto_error=True)

def get_current_user(token: str = Depends(oauth2_scheme),db=Depends(get_db)):
    """获取当前用户信息"""
    try:
        payload = decode_access_token(token)  # 如果签名无效或过期会抛异常
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                             detail="Invalid or expired token")       
    user_id = payload.get("user_id")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                             detail="Invalid token payload")    
    user = db.query(User).filter(User.id == user_id).first()
    if not user or str(user.status) != "1":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                             detail="User not found")
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """判断当前用户角色是否为 admin"""
    if current_user.role != "admin":
        raise BusinessException(message="无权限访问", code=403)
    return current_user