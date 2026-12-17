from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_user
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest, ReservationResponse
from app.services import reservation_service

router = APIRouter(prefix="/reservations", tags=["预约管理"])


@router.post("")
def create_reservation(
    data: ReservationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reservation = reservation_service.create_reservation(db, current_user, data)
    return ResponseModel.success(
        message="预约提交成功",
        data=ReservationResponse.model_validate(reservation)
    )


@router.get("/my")
def my_reservations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = reservation_service.get_my_reservations(db, user.id, 1, 100)
    return ResponseModel.success(data=data.items)