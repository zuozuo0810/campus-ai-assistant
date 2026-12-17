from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.lab import Gym


class FitnessEquipment(Base):
    __tablename__ = "equipments"
    __table_args__ = {"comment": "健身器材表"}

    gym_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), comment="所属健身房", nullable=True)
    name: Mapped[str] = mapped_column(String(50), comment="器材名称", nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), comment="说明")
    img: Mapped[str | None] = mapped_column(String(200), comment="图片")
    spec: Mapped[str | None] = mapped_column(String(100), comment="型号规格")
    quantity: Mapped[int] = mapped_column(Integer, comment="数量", default=1)
    status: Mapped[int] = mapped_column(default=1, comment="状态: 0-维修, 1-正常")

    gym: Mapped[Gym] = relationship()
