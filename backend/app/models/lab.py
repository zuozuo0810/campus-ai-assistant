from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer
from app.database import Base


class Gym(Base):
    __tablename__ = "labs"
    __table_args__ = {"comment": "健身房信息表"}

    name: Mapped[str] = mapped_column(String(50), nullable=False, comment="健身房名称")
    description: Mapped[str | None] = mapped_column(String(200), comment="健身房描述")
    img: Mapped[str | None] = mapped_column(String(100), comment="封面", nullable=True)
    location: Mapped[str | None] = mapped_column(String(100), comment="位置")
    capacity: Mapped[int] = mapped_column(default=0, comment="可容纳人数")
    open_time: Mapped[str | None] = mapped_column(String(10), comment="开放时段-开始")
    close_time: Mapped[str | None] = mapped_column(String(10), comment="开放时段-结束")
    status: Mapped[int] = mapped_column(default=1, comment="状态：1-启用，0-停用")
