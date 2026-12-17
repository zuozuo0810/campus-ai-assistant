from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import User
from app.models.lab import Gym
from app.models.equipment import FitnessEquipment


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = {"comment": "预约信息"}

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), comment="预约人", nullable=False
    )
    gym_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), comment="健身房", nullable=False
    )
    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipments.id"), comment="器材，空表示只预约健身房", nullable=True
    )
    date: Mapped[str] = mapped_column(
        String(20), comment="预约日期", nullable=False
    )
    start_time: Mapped[str] = mapped_column(
        String(20), comment="开始时间", nullable=False
    )
    end_time: Mapped[str] = mapped_column(
        String(20), comment="结束时间", nullable=False
    )
    remark: Mapped[str] = mapped_column(
        String(255), comment="备注", nullable=True
    )
    status: Mapped[int] = mapped_column(
        comment="预约状态 0待审核 1已通过 2已拒绝 3已取消", default=0
    )

    user: Mapped[User] = relationship()
    gym: Mapped[Gym] = relationship()
    equipment: Mapped[FitnessEquipment] = relationship()
