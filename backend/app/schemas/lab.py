from pydantic import BaseModel, Field, ConfigDict

from app.commmon.response import PageResponse


class GymResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    img: str | None = None
    location: str | None = None
    capacity: int = 0
    open_time: str | None = None
    close_time: str | None = None
    status: int = 1

    model_config = ConfigDict(from_attributes=True)


class GymCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, description="健身房名称")
    description: str | None = None
    img: str | None = None
    location: str | None = None
    capacity: int = 0
    open_time: str | None = None
    close_time: str | None = None
    status: int = 1


class GymUpdateRequest(BaseModel):
    """所有字段可选，传的才改"""
    name: str | None = None
    description: str | None = None
    img: str | None = None
    location: str | None = None
    capacity: int | None = None
    open_time: str | None = None
    close_time: str | None = None
    status: int | None = None


GymPageResponse = PageResponse[GymResponse]
