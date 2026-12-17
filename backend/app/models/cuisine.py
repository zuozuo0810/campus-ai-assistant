from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer

class Cuisine(Base):
    __tablename__ = "cuisines"
    __table_args__ = {"comment": "菜品信息表"}
    name: Mapped[str] = mapped_column(String(50),   comment="菜品名称",nullable=False)
    img: Mapped[str | None] = mapped_column(String(200), comment="图片")
    canteen : Mapped[str] = mapped_column(String(50),   comment="所在食堂及楼层", nullable=False)
    stall : Mapped[str] = mapped_column(String(50),   comment="在哪个窗口", nullable=False)
    price: Mapped[int] = mapped_column(Integer, comment="价格", nullable=False)
    ingredients : Mapped[str] = mapped_column(String(50),   comment="主要原料", nullable=False)
    description: Mapped[str | None ] = mapped_column(String(255),   comment="菜品简介")
    status: Mapped[int] = mapped_column(comment="状态:1-正常，0-停用",nullable=False,default=1)
