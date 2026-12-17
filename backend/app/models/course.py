from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String

class Course(Base):
    __tablename__ = "courses"
    __table_args__ = {"comment": "课程信息表"}
    name: Mapped[str] = mapped_column(String(50),   comment="课程名称",nullable=False)
    code : Mapped[str] = mapped_column(String(50),   comment="课程编码",unique =True , nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), comment="课程简介", nullable=True)
    
    status: Mapped[int] = mapped_column(comment="状态:1-正常，0-停用",nullable=False,default=1)
