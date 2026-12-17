from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.chat_history import ChatHistory
from app.models.chat_summary import ChatSummary

# 每次拼接给模型的最近原始消息条数（成对，即 user+assistant 各计一条）
HISTORY_LIMIT = 10
# 累积多少条对话后触发一次摘要生成（只统计原始消息条数）
SUMMARY_THRESHOLD = 20
# 上次摘要覆盖到第几条（记录在 ChatSummary 里用不到，改为按阈值窗口计算）


def load_history(db: Session, user_id: int) -> list[dict]:
    """按时间正序加载该用户最近 N 条原始对话，返回 [{"role", "content"}, ...]"""
    rows = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == user_id)
        .order_by(desc(ChatHistory.id))
        .limit(HISTORY_LIMIT)
        .all()
    )
    rows.reverse()  # 倒序取回后反转为时间正序
    return [{"role": r.role, "content": r.content} for r in rows]


def save_message(db: Session, user_id: int, role: str, content: str) -> None:
    """保存一条消息到历史表"""
    if not content or not content.strip():
        return
    db.add(ChatHistory(user_id=user_id, role=role, content=content.strip()))
    db.commit()


def clear_history(db: Session, user_id: int) -> int:
    """清空某用户全部历史，返回删除条数"""
    deleted = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == user_id)
        .delete()
    )
    db.commit()
    return deleted


# ---------- 长期记忆（摘要） ----------

def load_summary(db: Session, user_id: int) -> str:
    """返回该用户的长期摘要，没有则返回空字符串"""
    row = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .first()
    )
    return row.content if row else ""


def load_summary_last_id(db: Session, user_id: int) -> int:
    """返回摘要已覆盖到的最后一条消息 id，无摘要则返回 0"""
    row = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .first()
    )
    return row.last_message_id if row else 0


def load_facts(db: Session, user_id: int) -> str:
    """返回该用户的结构化关键事实，没有则返回空字符串"""
    row = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .first()
    )
    return row.facts if row else ""


def save_facts(db: Session, user_id: int, facts: str) -> None:
    """写入/覆盖该用户的关键事实"""
    row = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .first()
    )
    if row:
        row.facts = facts.strip()
        db.commit()
    else:
        db.add(ChatSummary(user_id=user_id, content="", facts=facts.strip()))
        db.commit()


def save_summary(db: Session, user_id: int, content: str, last_message_id: int | None = None) -> None:
    """写入/覆盖该用户的长期摘要（upsert）。

    last_message_id 为 None 时保持原值不变（用于手动编辑摘要时不打断进度）。
    """
    if not content or not content.strip():
        return
    row = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .first()
    )
    if row:
        row.content = content.strip()
        if last_message_id is not None:
            row.last_message_id = last_message_id
    else:
        db.add(ChatSummary(
            user_id=user_id,
            content=content.strip(),
            last_message_id=last_message_id if last_message_id is not None else 0,
        ))
    db.commit()


def clear_summary(db: Session, user_id: int) -> int:
    """清空该用户长期摘要，返回删除条数"""
    deleted = (
        db.query(ChatSummary)
        .filter(ChatSummary.user_id == user_id)
        .delete()
    )
    db.commit()
    return deleted


def count_history(db: Session, user_id: int) -> int:
    """统计该用户原始对话条数"""
    return (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == user_id)
        .count()
    )


def history_since(db: Session, user_id: int, last_id: int) -> list[dict]:
    """取该用户 id 大于 last_id 的新增对话（按时间正序），供增量摘要使用"""
    rows = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == user_id, ChatHistory.id > last_id)
        .order_by(ChatHistory.id)
        .all()
    )
    return [{"role": r.role, "content": r.content} for r in rows]


def history_last_id(db: Session, user_id: int) -> int:
    """返回该用户最新一条消息的 id，无消息则返回 0"""
    row = (
        db.query(ChatHistory.id)
        .filter(ChatHistory.user_id == user_id)
        .order_by(desc(ChatHistory.id))
        .first()
    )
    return row[0] if row else 0
