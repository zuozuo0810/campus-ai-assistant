from pydantic import BaseModel, ConfigDict, Field


class CuisineResponse(BaseModel):
    """菜品响应"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    img: str | None = None
    canteen: str
    stall: str
    price: int
    ingredients: str
    description: str | None = None
    status: int = 1


class CuisineCreateRequest(BaseModel):
    """新增菜品请求"""
    name: str = Field(..., min_length=1, description="菜品名称")
    img: str | None = Field(None, description="图片地址")
    canteen: str = Field(..., min_length=1, description="所在食堂及楼层")
    stall: str = Field(..., min_length=1, description="窗口")
    price: int = Field(..., ge=0, description="价格")
    ingredients: str = Field(..., min_length=1, description="主要原料")
    description: str | None = Field(None, description="菜品简介")
    status: int = Field(1, description="状态:1-正常，0-停用")


class CuisineUpdateRequest(BaseModel):
    """更新菜品请求（所有字段可选）"""
    name: str | None = Field(None, min_length=1, description="菜品名称")
    img: str | None = Field(None, description="图片地址")
    canteen: str | None = Field(None, min_length=1, description="所在食堂及楼层")
    stall: str | None = Field(None, min_length=1, description="窗口")
    price: int | None = Field(None, ge=0, description="价格")
    ingredients: str | None = Field(None, min_length=1, description="主要原料")
    description: str | None = Field(None, description="菜品简介")
    status: int | None = Field(None, description="状态:1-正常，0-停用")
