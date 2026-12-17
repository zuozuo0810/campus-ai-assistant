from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.database import get_db
from app.dependence.auth import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.schedule import (
    ScheduleCreateRequest, ScheduleUpdateRequest,
    MyScheduleCreateRequest, MyScheduleUpdateRequest,
    BatchScheduleCreateRequest, ScheduleParseRequest,
)
from app.services import schedule_service

router = APIRouter(prefix="/schedules", tags=["课表相关的API接口"])


@router.get("")
def list_page_schedules(
    user_id: int | None = Query(default=None, description="按用户筛选（仅管理员有效）"),
    weekday: int | None = Query(default=None, ge=1, le=7, description="星期几(1=周一 ~ 7=周日)"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=10, ge=1, le=100, description="每页条数"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # 非管理员只能查看自己的课表
    if getattr(current_user, "role", None) != "admin":
        user_id = current_user.id

    data = schedule_service.list_page_schedules(
        db, user_id=user_id, weekday=weekday, page=page, page_size=page_size
    )
    return ResponseModel.success(data=data)


@router.post("")
def create_schedule(
    data: ScheduleCreateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    schedule = schedule_service.create_schedule(db, data)
    return ResponseModel.success(data=schedule)


@router.put("/{schedule_id}")
def update_schedule(
    schedule_id: int,
    data: ScheduleUpdateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    schedule = schedule_service.update_schedule(db, schedule_id, data)
    return ResponseModel.success(data=schedule)


@router.delete("/{schedule_id}")
def delete_schedule(
    schedule_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    schedule_service.delete_schedule(db, schedule_id)
    return ResponseModel.success(message="删除成功")


# ============ 学生自助录入（无需管理员）============

@router.post("/my")
def create_my_schedule(
    data: MyScheduleCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生自助新增自己的课表（课程名自由填写）"""
    schedule = schedule_service.create_my_schedule(db, user.id, data)
    return ResponseModel.success(data=schedule, message="添加成功")


@router.post("/my/batch")
def batch_create_my_schedules(
    data: BatchScheduleCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生自助批量新增课表（拍照识别确认后保存）"""
    items = schedule_service.batch_create_my_schedules(db, user.id, data.items)
    return ResponseModel.success(data=items, message=f"已保存 {len(items)} 门课程")


@router.put("/my/{schedule_id}")
def update_my_schedule(
    schedule_id: int,
    data: MyScheduleUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生自助更新自己的课表"""
    schedule = schedule_service.update_my_schedule(db, user.id, schedule_id, data)
    return ResponseModel.success(data=schedule, message="保存成功")


@router.delete("/my/{schedule_id}")
def delete_my_schedule(
    schedule_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生自助删除自己的课表"""
    schedule_service.delete_my_schedule(db, user.id, schedule_id)
    return ResponseModel.success(message="删除成功")


@router.post("/parse-image")
def parse_schedule_image(
    data: ScheduleParseRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """拍照识别课表：上传图片，AI 解析出课程列表，供学生确认后保存。

    注意：视觉模型识别耗时约 2~3 分钟，网页端可用此同步接口；
    微信小程序因请求超时上限 60 秒，应改用 /parse-image/async + /parse-image/result 异步接口。
    """
    from app.services.schedule_ocr_service import parse_schedule_image as _parse
    items = _parse(data)
    return ResponseModel.success(data={"items": items}, message="识别完成")


@router.post("/parse-image/async")
def parse_schedule_image_async(
    data: ScheduleParseRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """拍照识别课表（异步）：立即返回 task_id，后台识别，前端轮询结果。

    适用于微信小程序等请求超时受限（60 秒）的客户端。
    """
    from app.services.schedule_ocr_service import parse_schedule_image as _parse
    from app.services.async_task_manager import submit_task

    # 后台线程里只跑纯函数 _parse（不依赖 request 上下文），data 为只读 pydantic 对象
    task_id = submit_task(lambda: _parse(data))
    return ResponseModel.success(data={"task_id": task_id}, message="已提交识别任务")


@router.get("/parse-image/result/{task_id}")
def get_schedule_parse_result(
    task_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """查询异步识别任务结果。status: pending|running|success|failed"""
    from app.services.async_task_manager import get_task

    task = get_task(task_id)
    if task is None:
        return ResponseModel.error(code=404, message="任务不存在或已过期")

    if task["status"] == "success":
        return ResponseModel.success(data={"status": "success", "items": task["result"]}, message="识别完成")
    if task["status"] == "failed":
        return ResponseModel.error(code=500, message=task["error"] or "识别失败")
    # pending / running
    return ResponseModel.success(data={"status": task["status"], "items": []}, message="识别中")
