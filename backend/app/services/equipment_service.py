from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.commmon.exceptions import BusinessException
from app.commmon.response import PageResponse
from app.models.equipment import FitnessEquipment
from app.schemas.equipment import (
    FitnessEquipmentCreateRequest,
    FitnessEquipmentPageResponse,
    FitnessEquipmentResponse,
    FitnessEquipmentUpdateRequest,
)

MAX_PAGE_SIZE = 100


def _escape_like(value: str) -> str:
    return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def get_fitness_equipment_info(equipment: FitnessEquipment) -> FitnessEquipmentResponse:
    return _to_response(equipment)


def get_fitness_equipment_page_list(db: Session, page: int, page_size: int,
                                    keywords: str | None = None, gym_id: int | None = None):
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10
    if page_size > MAX_PAGE_SIZE:
        page_size = MAX_PAGE_SIZE

    query = db.query(FitnessEquipment)
    if gym_id is not None:
        query = query.filter(FitnessEquipment.gym_id == gym_id)
    if keywords:
        pattern = f"%{_escape_like(keywords)}%"
        query = query.filter(
            or_(
                FitnessEquipment.name.ilike(pattern, escape='\\'),
                FitnessEquipment.spec.ilike(pattern, escape='\\'),
            )
        )

    total = query.count()
    items = (
        query
        .order_by(FitnessEquipment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return FitnessEquipmentPageResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[_to_response(item) for item in items],
    )


def create_fitness_equipment(db: Session, data: FitnessEquipmentCreateRequest):
    exist = db.query(FitnessEquipment).filter(
        FitnessEquipment.name == data.name,
        FitnessEquipment.gym_id == data.gym_id,
    ).first()
    if exist:
        raise BusinessException(message='该健身房已存在同名器材')
    equipment = FitnessEquipment(**data.model_dump())
    db.add(equipment)
    db.commit()
    db.refresh(equipment)
    return _to_response(equipment)


def update_fitness_equipment(db: Session, equipment_id: int, data: FitnessEquipmentUpdateRequest):
    equipment = db.query(FitnessEquipment).filter(FitnessEquipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message='器材不存在')

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(equipment, field, value)

    db.commit()
    db.refresh(equipment)
    return _to_response(equipment)


def delete_fitness_equipment(db: Session, equipment_id: int):
    equipment = db.query(FitnessEquipment).filter(FitnessEquipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message='器材不存在')
    db.delete(equipment)
    db.commit()


def _to_response(equipment: FitnessEquipment) -> FitnessEquipmentResponse:
    """把 ORM 对象转为响应模型，附带 gym_name"""
    data = {
        "id": equipment.id,
        "gym_id": equipment.gym_id,
        "gym_name": equipment.gym.name if equipment.gym else None,
        "name": equipment.name,
        "description": equipment.description,
        "img": equipment.img,
        "spec": equipment.spec,
        "quantity": equipment.quantity,
        "status": equipment.status,
    }
    return FitnessEquipmentResponse(**data)
