from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.commmon.exceptions import BusinessException
from app.commmon.response import ResponseModel as ApiResponse
from app.dependence.auth import get_current_user
from app.models.user import User
from app.services import mcp_client_service

router = APIRouter(prefix="/mcp", tags=["MCP 服务调试"])

_bearer = HTTPBearer(auto_error=False)

@router.get("/my-schedules")
async def get_my_schedules_by_mcp(
    user: Annotated[User, Depends(get_current_user)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    date: Annotated[
        str | None,
        Query(description="YYYY-MM-DD，不传返回全部"),
    ] = None,
):
    """走 MCP 课表服务查询当前用户的课表（调试用）"""
    if credentials is None:
        raise BusinessException(message="缺少 Authorization", code=401)

    authorization = f"{credentials.scheme} {credentials.credentials}"
    data = await mcp_client_service.call_get_my_schedules(authorization, date)
    return ApiResponse.success(data=data)