from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Schedule(Base):
    """课表信息表（按星期循环）"""
    __tablename__ = "schedules"
    __table_args__ = (
        # 同一学生、同一星期、同一节次不可重复排课
        UniqueConstraint("user_id", "weekday", "period", name="uk_user_weekday_period"),
        {"comment": "课表信息"},
    )

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, comment="学生ID"
    )
    weekday: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="星期几(1=周一 ~ 7=周日)"
    )
    period: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="节次"
    )
    start_time: Mapped[str | None] = mapped_column(
        String(10), nullable=True, comment="开始时间(HH:MM)"
    )
    end_time: Mapped[str | None] = mapped_column(
        String(10), nullable=True, comment="结束时间(HH:MM)"
    )
    course_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("courses.id"), nullable=True, comment="课程ID(可选，学生自助录入时可为空)"
    )
    course_name: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="课程名称(学生自由填写)"
    )
    location: Mapped[str | None] = mapped_column(
        String(100), nullable=True, comment="地点"
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )
