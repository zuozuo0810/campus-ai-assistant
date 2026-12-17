from pydantic import BaseModel, ConfigDict, Field


class GoalCreateRequest(BaseModel):
    title: str
    type: str = Field(default="study", description="study学习/fitness健身/diet饮食/other其他")
    description: str | None = None
    target_value: str | None = None
    deadline: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class GoalUpdateRequest(BaseModel):
    title: str | None = None
    type: str | None = None
    description: str | None = None
    target_value: str | None = None
    deadline: str | None = None
    status: int | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class GoalResponse(BaseModel):
    id: int
    user_id: int
    title: str
    type: str
    description: str | None = None
    target_value: str | None = None
    deadline: str | None = None
    status: int

    model_config = ConfigDict(from_attributes=True)


class TaskCreateRequest(BaseModel):
    goal_id: int | None = None
    task_date: str = Field(description="YYYY-MM-DD")
    title: str
    type: str = Field(default="study")
    time_slot: str | None = None
    duration: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class TaskUpdateRequest(BaseModel):
    goal_id: int | None = None
    task_date: str | None = None
    title: str | None = None
    type: str | None = None
    time_slot: str | None = None
    duration: str | None = None
    done: int | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class TaskResponse(BaseModel):
    id: int
    user_id: int
    goal_id: int | None = None
    goal_title: str | None = None
    task_date: str
    title: str
    type: str
    time_slot: str | None = None
    duration: str | None = None
    done: int

    model_config = ConfigDict(from_attributes=True)


class GeneratePlanRequest(BaseModel):
    target_date: str | None = Field(default=None, description="目标日期 YYYY-MM-DD，不传则默认今天")
    weekday: int | None = Field(default=None, ge=1, le=7, description="星期几，不传则自动计算")

    model_config = ConfigDict(str_strip_whitespace=True)
