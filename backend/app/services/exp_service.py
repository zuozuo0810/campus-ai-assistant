"""AI 助手经验与等级系统

规则：
- 学生完成一个每日任务（done: 0 -> 1）  AI 伙伴 +EXP_TASK
- 学生完成一个目标（status: 1 -> 2）    AI 伙伴 +EXP_GOAL
- 升级所需经验：level * EXP_PER_LEVEL（升到 level+1 需要 level*100）
- 经验溢出可连续升级
"""

from sqlalchemy.orm import Session
from app.models.ai_level import AiLevel

# 经验值配置
EXP_TASK = 10          # 每完成一个任务
EXP_GOAL = 30          # 每完成一个目标
EXP_PER_LEVEL = 100    # 每级所需经验基数


def exp_to_next(level: int) -> int:
    """当前等级升到下一级所需的总经验"""
    return level * EXP_PER_LEVEL


def _level_from_exp(exp: int) -> int:
    """根据总经验反推等级。升到 level L 累计需要 50*L*(L-1)。"""
    level = 1
    while exp >= 50 * level * (level + 1):
        level += 1
    return level


def _get_or_create(db: Session, user_id: int) -> AiLevel:
    row = db.query(AiLevel).filter(AiLevel.user_id == user_id).first()
    if not row:
        row = AiLevel(user_id=user_id, exp=0, level=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def get_exp_info(row: AiLevel) -> dict:
    """返回 {exp, level, exp_to_next, exp_in_level, progress}"""
    exp = row.exp or 0
    level = row.level or 1
    need = exp_to_next(level)
    base_exp = 50 * level * (level - 1)
    exp_in_level = max(0, exp - base_exp)
    progress = min(100, round(exp_in_level / need * 100)) if need > 0 else 100
    return {
        "exp": exp,
        "level": level,
        "exp_to_next": need,
        "exp_in_level": exp_in_level,
        "progress": progress,
    }


def get_ai_level(db: Session, user_id: int) -> dict:
    """获取某用户的 AI 伙伴等级信息"""
    row = _get_or_create(db, user_id)
    return get_exp_info(row)


def change_exp(db: Session, user_id: int, amount: int) -> dict:
    """给某用户的 AI 伙伴增减经验（amount 可正可负），自动升级/降级。

    - amount > 0：加经验
    - amount < 0：扣经验（完成的任务被取消时扣除），经验最低扣到 0
    返回最新经验信息（含是否升级、本次增减值）。
    """
    row = _get_or_create(db, user_id)
    old_level = row.level or 1
    row.exp = max(0, (row.exp or 0) + amount)
    row.level = _level_from_exp(row.exp)
    db.commit()
    db.refresh(row)
    info = get_exp_info(row)
    info["leveled_up"] = row.level > old_level
    info["leveled_down"] = row.level < old_level
    info["gained_exp"] = amount
    return info


def add_exp(db: Session, user_id: int, amount: int) -> dict:
    """给某用户的 AI 伙伴加经验（兼容旧调用，等价于 change_exp 加正数）。"""
    return change_exp(db, user_id, amount)
