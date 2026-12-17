from app.database import Base
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, Text


class ChatSummary(Base):
    """长期记忆表：每个用户一条摘要，浓缩全部历史对话"""
    __tablename__ = "chat_summary"
    __table_args__ = {"comment": "AI 对话长期记忆摘要表"}

    user_id: Mapped[int] = mapped_column(
        Integer, unique=True, index=True, comment="所属用户 id（唯一）", nullable=False
    )
    content: Mapped[str] = mapped_column(Text, comment="对话摘要内容", nullable=False)
    # 结构化关键事实：姓名、目标、过敏、偏好等易被摘要漏掉的硬信息
    facts: Mapped[str] = mapped_column(Text, comment="关键事实（结构化硬信息）", nullable=False, default="")
    # 摘要已覆盖到的最后一条消息 id，下次只合并 id 大于该值的增量对话
    last_message_id: Mapped[int] = mapped_column(
        Integer, comment="摘要已覆盖到的最后一条消息 id", nullable=False, default=0
    )
