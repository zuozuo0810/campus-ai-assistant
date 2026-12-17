from sqlalchemy import or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from app.commmon.exceptions import BusinessException
from app.models.user import User
from app.models.lab import Gym
from app.models.equipment import FitnessEquipment
from app.models.reservation import Reservation
from app.schemas.reservation import ReservationCreateRequest


def create_reservation(db: Session, current_user: User, data: ReservationCreateRequest):

    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M")

    if data.date < current_date:
        raise BusinessException(message="预约日期不能小于当前的日期")

    if data.end_time < data.start_time:
        raise BusinessException(message="预约的结束时间不能小于开始时间")

    if data.date == current_date and data.start_time < current_time:
        raise BusinessException(message="预约开始时间不能小于当前的时间")

    # 悲观锁：锁定健身房这一行，串行化「同健身房」的并发预约请求。
    # 并发下第二个请求会阻塞在这里，直到第一个请求 commit 释放锁，
    # 这样它再查冲突时就能看到已插入的记录，避免「先查后插」的竞态导致超卖。
    gym = (
        db.query(Gym)
        .filter(Gym.id == data.gym_id)
        .with_for_update()
        .first()
    )
    if not gym:
        raise BusinessException(message="健身房不存在")

    if gym.status != 1:
        raise BusinessException(message="健身房已关闭")

    if gym.open_time and data.start_time < gym.open_time:
        raise BusinessException(message="预约时间不能早于健身房的开放时间")

    if gym.close_time and data.end_time > gym.close_time:
        raise BusinessException(message="预约时间不能晚于健身房的关闭时间")

    # equipment_id 不为空 则表示这次是预约健身器材
    if data.equipment_id:
        equipment = (
            db.query(FitnessEquipment).filter(FitnessEquipment.id == data.equipment_id).first()
        )
        if equipment.status != 1:
            raise BusinessException(message="器材正在维修")

    # 检查健身房或器材是否已被预约
    query = db.query(Reservation).filter(
        Reservation.gym_id == data.gym_id,
        Reservation.date == data.date,
        Reservation.status.in_((0, 1)),  # 0表示待审核 1已通过
        Reservation.start_time < data.end_time,
        Reservation.end_time > data.start_time,
    )
    if data.equipment_id:
        query = query.filter(Reservation.equipment_id == data.equipment_id)  # 预约器材
    else:
        query = query.filter(Reservation.equipment_id.is_(None))  # 只预约健身房

    if query.first():
        raise BusinessException(message="该时段已预约")

    reservation = Reservation(
        user_id=current_user.id,
        gym_id=data.gym_id,
        equipment_id=data.equipment_id,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        remark=data.remark,
        status=0,  # 待审核
    )
    db.add(reservation)
    try:
        db.commit()
    except IntegrityError:
        # 数据库层最后一道防线：唯一约束冲突时兜底，防止并发穿透后重复插入
        db.rollback()
        raise BusinessException(message="该时段已被预约，请重新选择")
    return reservation


def get_my_reservations(db: Session, user_id: int):
    return (
        db.query(Reservation)
        .filter(Reservation.user_id == user_id)
        .order_by(Reservation.date.desc(), Reservation.start_time)
        .all()
    )
