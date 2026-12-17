from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class StudyPlanCreateRequest(BaseModel):
    """保存学习计划"""

    content: str = Field(min_length=1, description="计划内容")

    model_config = ConfigDict(str_strip_whitespace=True)


class StudyPlanUpdateRequest(BaseModel):
    """更新学习计划"""
    content: str = Field(min_length=1, description="计划内容")

    model_config = ConfigDict(str_strip_whitespace=True)


class StudyPlanResponse(BaseModel):
    """学习计划返回"""

    id: int
    user_id: int
    content: str
    create_time: datetime | None = None
    update_time: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
