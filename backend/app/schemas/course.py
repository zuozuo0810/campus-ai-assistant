from pydantic import BaseModel, ConfigDict, Field


class CourseCreateRequest(BaseModel):
    """新增课程的请求对象"""
    name: str = Field(..., min_length=1, description="课程名称")
    code: str = Field(..., min_length=1, description="课程编码")
    description: str | None = Field(None, description="课程简介")
    status: int = Field(1, description="状态:1-正常，0-停用")

class CourseUpdateRequest(BaseModel):
    """更新课程"""
    name: str | None = None
    code: str | None = None
    description: str | None = None
    status : int | None = None

class CourseResponse(BaseModel):
    """更新课程"""
    id: int
    name: str 
    code: str 
    description: str | None = None
    status : int 

    model_config = ConfigDict(from_attributes=True)