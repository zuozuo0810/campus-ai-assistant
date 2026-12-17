from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Task(Base):
    """每日任务表：AI 根据目标+课表生成的每日计划"""
    __tablename__ = "tasks"
    __table_args__ = {"comment": "每日任务"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, comment="用户ID"
    )
    goal_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("goals.id"), nullable=True, comment="关联目标ID"
    )
    task_date: Mapped[str] = mapped_column(
        String(10), nullable=False, comment="任务日期 YYYY-MM-DD"
    )
    title: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="任务标题"
    )
    type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="study", comment="类型: study/fitness/diet/other"
    )
    time_slot: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="时间段，如'上午''下午14:00-15:00'"
    )
    duration: Mapped[str | None] = mapped_column(
        String(20), nullable=True, comment="时长，如'2小时''40分钟'"
    )
    done: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="是否完成:0未完成 1已完成"
    )
