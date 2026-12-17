from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ScheduleCreateRequest(BaseModel):
    """管理员新增课表。"""

    user_id: int
    weekday: int = Field(ge=1, le=7, description="星期几(1=周一 ~ 7=周日)")
    period: str
    start_time: str | None = None
    course_id: int
    location: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class ScheduleUpdateRequest(BaseModel):
    """管理员更新课表。"""

    user_id: int | None = None
    weekday: int | None = Field(default=None, ge=1, le=7)
    period: str | None = None
    start_time: str | None = None
    course_id: int | None = None
    course_name: str | None = None
    location: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class MyScheduleCreateRequest(BaseModel):
    """学生自助新增自己的课表（课程名自由填写）。"""

    weekday: int = Field(ge=1, le=7, description="星期几(1=周一 ~ 7=周日)")
    period: str = Field(min_length=1, description="节次，如'第1-2节'")
    start_time: str | None = Field(default=None, description="开始时间 HH:MM，如 08:00")
    end_time: str | None = Field(default=None, description="结束时间 HH:MM，如 09:40")
    course_name: str = Field(min_length=1, description="课程名称")
    location: str | None = Field(default=None, description="上课地点")

    model_config = ConfigDict(str_strip_whitespace=True)


class MyScheduleUpdateRequest(BaseModel):
    """学生自助更新自己的课表。"""

    weekday: int | None = Field(default=None, ge=1, le=7)
    period: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    course_name: str | None = None
    location: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class BatchScheduleCreateRequest(BaseModel):
    """批量新增课表（拍照识别后确认保存）。"""

    items: list[MyScheduleCreateRequest]


class ScheduleParseRequest(BaseModel):
    """拍照识别课表：传图片 base64 或图片访问 url。"""

    image_base64: str | None = Field(default=None, description="图片 base64（不含 data: 前缀）")
    image_url: str | None = Field(default=None, description="图片访问路径，如 /uploads/xxx.png")


class ScheduleResponse(BaseModel):
    """课表返回（联表带出账号、姓名、课程名，方便页面直接展示）。"""

    id: int
    user_id: int
    username: str | None = None
    real_name: str | None = None
    weekday: int
    weekday_text: str | None = None   # 星期文字，如"周三"
    period: str
    start_time: str | None = None
    end_time: str | None = None
    course_id: int | None = None
    course_name: str | None = None
    location: str | None = None

    model_config = ConfigDict(from_attributes=True)
