from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_admin
from app.schemas.course import CourseCreateRequest, CourseResponse, CourseUpdateRequest
from app.models.course import Course
from app.models.user import User
from app.services import course_service

router = APIRouter(prefix="/courses", tags=["课程管理"])


@router.get("")
def list_courses(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数"),
    keywords: str | None = Query(default=None, description="按名称/编码/简介模糊查询"),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    data = course_service.list_courses(db, page, page_size, keywords)
    return ResponseModel.success(data=data)


@router.get("/{course_id}")
def get_course(
    course_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    row = db.query(Course).filter(Course.id == course_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="课程不存在")
    return ResponseModel.success(data=CourseResponse.model_validate(row))


@router.post("")
def create_course(
    body: CourseCreateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course = course_service.create_course(db, body)
    return ResponseModel.success(data=course)


@router.put("/{course_id}")
def update_course(
    course_id: int,
    body: CourseUpdateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course = course_service.update_course(db, course_id, body)
    return ResponseModel.success(data=course)


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course_service.delete_course(db, course_id)
    return ResponseModel.success()
