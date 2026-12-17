from typing import Annotated

import httpx
from fastapi import APIRouter, Body, Depends, status
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.commmon.exceptions import BusinessException
from app.commmon.response import ResponseModel as Response
from app.config import settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth_service
from app.utils.jwt import create_access_token

router = APIRouter(prefix="/auth", tags=["权限认证"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/token", summary="获取访问令牌")
def get_token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    """OAuth2 密码模式：用用户名密码换取 Bearer Token"""
    try:
        result = auth_service.login(
            db,
            LoginRequest(username=form.username, password=form.password),
        )
    except BusinessException:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "invalid_grant",
                "error_description": "用户名或密码错误",
            },
        )

    return TokenResponse(
        access_token=result.token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRE_HOURS * 3600,
    )


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    auth_service.register(db, data)
    return Response.success(message="Registration successful")


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    result = auth_service.login(db, data)
    return Response.success(message="Login successful", data=result)


@router.post("/wechat-login")
async def wechat_login(
    body: dict = Body(default={}),
    db: Session = Depends(get_db),
):
    """微信一键登录：用小程序 wx.login 获取的 code 换取 token"""
    code = body.get("code", "")
    if not code:
        raise BusinessException(message="缺少 code 参数")

    # 向微信服务器换取 openid
    url = "https://api.weixin.qq.com/sns/jscode2session"
    params = {
        "appid": settings.WECHAT_APPID,
        "secret": settings.WECHAT_SECRET,
        "js_code": code,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=10)
        data = resp.json()

    if "openid" not in data:
        raise BusinessException(message="微信登录失败：" + data.get("errmsg", "未知错误"))

    openid = data["openid"]

    # 查找或创建用户
    user = db.query(User).filter(User.openid == openid).first()
    if not user:
        # 自动创建微信用户
        user = User(
            username=f"wx_{openid[:16]}",
            password="",  # 微信用户无密码
            name=f"微信用户",
            role="student",
            openid=openid,
            status=1,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    if str(user.status) != "1":
        raise BusinessException(message="账号已被禁用")

    token = create_access_token(user.id)
    return Response.success(
        message="Login successful",
        data={
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "name": user.name,
                "role": user.role,
                "avatar": user.avatar,
            },
        },
    )
