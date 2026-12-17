from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.commmon.exceptions import BusinessException
from app.commmon.response import PageResponse
from app.models.lab import Gym
from app.schemas.lab import (
    GymCreateRequest,
    GymPageResponse,
    GymResponse,
    GymUpdateRequest,
)

MAX_PAGE_SIZE = 100


def _escape_like(value: str) -> str:
    return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def get_gym_info(gym: Gym) -> GymResponse:
    return GymResponse.model_validate(gym)


def get_gym_page_list(db: Session, page: int,
                      page_size: int,
                      keywords: str | None = None,
                      status: int | None = None):
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10
    if page_size > MAX_PAGE_SIZE:
        page_size = MAX_PAGE_SIZE

    query = db.query(Gym)
    if keywords:
        pattern = f"%{_escape_like(keywords)}%"
        query = query.filter(
            or_(
                Gym.name.ilike(pattern, escape='\\'),
                Gym.description.ilike(pattern, escape='\\'),
            )
        )
    if status:
        query = query.filter(Gym.status == status)
    total = query.count()
    items = (
        query
        .order_by(Gym.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return GymPageResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )


def create_gym(db: Session, data: GymCreateRequest):
    exist = db.query(Gym).filter(Gym.name == data.name).first()
    if exist:
        raise BusinessException(message='健身房已存在')
    gym = Gym(**data.model_dump())
    db.add(gym)
    db.commit()
    db.refresh(gym)
    return GymResponse.model_validate(gym)


def update_gym(db: Session, gym_id: int, data: GymUpdateRequest):
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise BusinessException(message='健身房不存在')

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(gym, field, value)

    db.commit()
    db.refresh(gym)
    return GymResponse.model_validate(gym)


def delete_gym(db: Session, gym_id: int):
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise BusinessException(message='健身房不存在')
    db.delete(gym)
    db.commit()
