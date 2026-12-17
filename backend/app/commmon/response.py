from pydantic import BaseModel, Field
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class ResponseModel(BaseModel):
    code: int
    message: str
    data: Any = None

    @classmethod
    def success(cls, message: str = "Success", data: Any = None):
        return cls(code=200, message=message, data=data)

    @classmethod
    def error(cls, code: int = 500, message: str = "Error", data: Any = None):
        return cls(code=code, message=message, data=data)


class PageResponse(BaseModel, Generic[T]):
    """通用分页响应，T 为单条数据的模型类型"""

    total: int = Field(..., description="符合条件的总条数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页条数")
    items: list[T] = Field(default_factory=list, description="当前页数据")
