from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReservationCreateRequest(BaseModel):
    gym_id: int = Field(..., description="健身房 ID")
    equipment_id: int | None = Field(None, description="器材 ID，不填则只预约健身房")
    date: str = Field(..., description="预约日期 YYYY-MM-DD")
    start_time: str = Field(..., description="开始时间 HH:mm")
    end_time: str = Field(..., description="结束时间 HH:mm")
    remark: str | None = Field(None, description="备注")


class ReservationResponse(BaseModel):
    id: int
    user_id: int
    gym_id: int
    equipment_id: int | None = None
    date: str
    start_time: str
    end_time: str
    remark: str | None = None
    status: int = 0
    create_time: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
