from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AiLevel(Base):
    """AI 助手养成表：每个用户养成一个专属 AI 伙伴，记录其经验与等级"""
    __tablename__ = "ai_level"
    __table_args__ = {"comment": "AI助手经验等级"}

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, unique=True, comment="用户ID"
    )
    exp: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="AI经验值")
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=1, comment="AI等级")
