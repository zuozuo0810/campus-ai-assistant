from pydantic import BaseModel, Field, ConfigDict

from app.commmon.response import PageResponse


class FitnessEquipmentResponse(BaseModel):
    id: int
    gym_id: int
    gym_name: str | None = None      # 通过 relationship 取
    name: str
    description: str | None = None
    img: str | None = None
    spec: str | None = None
    quantity: int = 1
    status: int = 1

    model_config = ConfigDict(from_attributes=True)


class FitnessEquipmentCreateRequest(BaseModel):
    gym_id: int = Field(..., description="所属健身房 ID")
    name: str = Field(..., min_length=1, description="器材名称")
    description: str | None = None
    img: str | None = None
    spec: str | None = None
    quantity: int = Field(1, ge=1, description="数量")
    status: int = Field(1, description="状态：1-正常，0-维修")


class FitnessEquipmentUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    img: str | None = None
    spec: str | None = None
    quantity: int | None = None
    status: int | None = None


FitnessEquipmentPageResponse = PageResponse[FitnessEquipmentResponse]
