from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Goal(Base):
    """目标表：用户设定的长期/短期目标"""
    __tablename__ = "goals"
    __table_args__ = {"comment": "目标"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, comment="用户ID"
    )
    title: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="目标标题"
    )
    type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="study", comment="目标类型: study学习/fitness健身/diet饮食/other其他"
    )
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="目标详细描述"
    )
    target_value: Mapped[str | None] = mapped_column(
        String(100), nullable=True, comment="期望达成值，如'期末高数90分''减脂3kg'"
    )
    deadline: Mapped[str | None] = mapped_column(
        String(30), nullable=True, comment="截止时间(文本，如'期末前''一个月后')"
    )
    status: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, comment="状态:1进行中 2已完成 0已放弃"
    )
