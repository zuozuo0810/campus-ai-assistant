from pydantic import BaseModel, Field, ConfigDict

from app.commmon.response import PageResponse


class UserResponse(BaseModel):
    id: int = Field(..., description="The unique identifier of the user")
    username: str = Field(..., description="The username of the user")
    name: str = Field(..., description="The name of the user")
    role: str = Field(..., description="The role of the user")
    email: str | None = Field(None, description="The email address of the user")
    phone: str | None = Field(None, description="The phone number of the user")
    avatar: str | None = None
    university: str | None = Field(None, description="大学")
    major: str | None = Field(None, description="专业")
    bio: str | None = Field(None, description="自我介绍")
    interests: str | None = Field(None, description="喜好")
    hobbies: str | None = Field(None, description="爱好")
    exp: int = Field(0, description="经验值")
    level: int = Field(1, description="等级")
    status: int = Field(..., description="The status of the user")

    model_config = ConfigDict(
        from_attributes=True)


class UserCreateRequest(BaseModel):
    """管理员新建用户"""
    username: str = Field(..., description="账号")
    password: str = Field(..., min_length=6, max_length=20, description="密码")
    name: str = Field(..., description="姓名")
    role: str = Field('student', description="角色")
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    university: str | None = None
    major: str | None = None
    bio: str | None = None
    interests: str | None = None
    hobbies: str | None = None
    status: int = Field(1, description="状态：1-激活，0-未激活")


class UserUpdateRequest(BaseModel):
    """用户修改自己的资料 —— 不含 role / status，防止自助提权"""
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    university: str | None = None
    major: str | None = None
    bio: str | None = None
    interests: str | None = None
    hobbies: str | None = None


class UserAdminUpdateRequest(BaseModel):
    """管理员修改他人资料 —— 额外可改角色和状态"""
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    university: str | None = None
    major: str | None = None
    bio: str | None = None
    interests: str | None = None
    hobbies: str | None = None
    role: str | None = None
    status: int | None = None


class PasswordUpdateRequest(BaseModel):
    old_password: str = Field(..., description="原密码")
    new_password: str = Field(..., min_length=6, max_length=20, description="新密码，6-20位")


# 用户列表分页 = 通用分页 + UserResponse
UserPageResponse = PageResponse[UserResponse]
