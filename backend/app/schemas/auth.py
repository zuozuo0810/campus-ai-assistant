from pydantic import BaseModel, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    username: str = Field(..., description="The username for login")
    password: str = Field(..., description="The password for login")


class RegisterRequest(BaseModel):
    username: str = Field(..., description="The username for login")
    password: str = Field(..., description="The password for login")
    name: str | None = None


class LoginResponse(BaseModel):
    token: str
    user: UserResponse
