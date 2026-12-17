from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, Text


class ChatHistory(Base):
    __tablename__ = "chat_history"
    __table_args__ = {"comment": "AI 对话历史表（云端记忆）"}

    user_id: Mapped[int] = mapped_column(Integer, index=True, comment="所属用户 id", nullable=False)
    role: Mapped[str] = mapped_column(String(20), comment="角色: user / assistant", nullable=False)
    content: Mapped[str] = mapped_column(Text, comment="消息内容", nullable=False)
