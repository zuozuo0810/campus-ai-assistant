from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.models.user import User
from app.schemas.user import (
    PasswordUpdateRequest,
    UserAdminUpdateRequest,
    UserCreateRequest,
    UserUpdateRequest,
)
from app.dependence.auth import get_current_admin, get_current_user
from app.services import user_service, exp_service

router = APIRouter(prefix="/user", tags=["用户信息"])


@router.get("/me")
def user_info(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return ResponseModel.success(data=user_service.get_user_info(current_user))


@router.get("/exp")
def user_exp(current_user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    """获取当前用户的 AI 伙伴经验与等级信息"""
    return ResponseModel.success(data=exp_service.get_ai_level(db, current_user.id))


@router.put("/me")
def update_user_info(data: UserUpdateRequest,
                     current_user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    """修改自己的资料"""
    res = user_service.update_user_info(db, current_user, data)
    return ResponseModel.success(data=res)


@router.put("/password")
def update_password(data: PasswordUpdateRequest,
                    current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """修改自己的密码"""
    user_service.update_password(db, current_user, data)
    return ResponseModel.success()


@router.get("/list")
def get_user_list(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数，最大 100"),
    keywords: str | None = Query(None, description="账号或姓名关键字，模糊匹配"),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """分页查询用户列表（仅管理员）"""
    res = user_service.get_user_page_list(db, page, page_size, keywords)
    return ResponseModel.success(data=res)


@router.post("")
def create_user(data: UserCreateRequest,
                admin: User = Depends(get_current_admin),
                db: Session = Depends(get_db)):
    """新增用户（仅管理员）"""
    res = user_service.create_user(db, data)
    return ResponseModel.success(data=res)


@router.put("/{user_id}")
def update_user(user_id: int,
                data: UserAdminUpdateRequest,
                admin: User = Depends(get_current_admin),
                db: Session = Depends(get_db)):
    """修改指定用户资料，可改角色和状态（仅管理员）"""
    res = user_service.update_user(db, user_id, data)
    return ResponseModel.success(data=res)


@router.delete("/{user_id}")
def delete_user(user_id: int,
                admin: User = Depends(get_current_admin),
                db: Session = Depends(get_db)):
    """删除用户（仅管理员）"""
    user_service.delete_user(db, user_id, admin)
    return ResponseModel.success()
