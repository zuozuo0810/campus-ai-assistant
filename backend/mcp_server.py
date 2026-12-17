from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from pydantic import Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.commmon.exceptions import BusinessException
from app.config import settings
from app.dependence.mcp_auth import admin_id_from_authorization, user_id_from_authorization
from app.models.cuisine import Cuisine
from app.models.lab import Gym
from app.models.equipment import FitnessEquipment
from app.models.goal import Goal
from app.schemas.cuisine import CuisineResponse
from app.schemas.lab import GymResponse
from app.schemas.equipment import FitnessEquipmentResponse
from app.services.schedule_service import list_schedules
from app.services import sport_service, food_service, food_vision_service
from app.database import session_local

mcp = FastMCP("campus-course-agent")


def _current_user_id() -> int:
    """从当前 HTTP 请求头拿到 authorization，解析出 user_id"""
    headers = get_http_headers() or {}
    auth = headers.get("authorization") or headers.get("Authorization")
    return user_id_from_authorization(auth)


@mcp.tool()
def get_my_schedules(
    weekday: Annotated[
        int | None,
        Field(description="星期几(1=周一 ~ 7=周日)；不传则返回该学生的全部课表"),
    ] = None,
) -> dict:
    """查询当前登录学生的课表（按星期可选过滤），返回课程名、星期、节次、开始时间、地点等字段。"""
    user_id = _current_user_id()

    db: Session = session_local()
    try:
        rows = list_schedules(db, user_id=user_id, weekday=weekday)
    except BusinessException as exc:
        raise ToolError(exc.message)
    finally:
        db.close()

    return {
        "total": len(rows),
        "items": [r.model_dump() for r in rows],
    }


@mcp.tool()
def search_gyms(
    keyword: Annotated[
        str | None,
        Field(description="按健身房名称或位置模糊搜索关键词，如'一体育馆'"),
    ] = None,
    limit: Annotated[
        int,
        Field(description="最多返回条数，默认10，最大30"),
    ] = 10,
) -> dict:
    """搜索校园健身房。支持按名称、位置模糊搜索，返回健身房名称、位置、容量、开放时段等信息。"""
    limit = min(max(limit, 1), 30)

    db: Session = session_local()
    try:
        query = db.query(Gym).filter(Gym.status == 1)

        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    Gym.name.ilike(kw),
                    Gym.location.ilike(kw),
                    Gym.description.ilike(kw),
                )
            )

        total = query.count()
        rows = query.order_by(Gym.id.desc()).limit(limit).all()

        return {
            "total": total,
            "returned": len(rows),
            "items": [GymResponse.model_validate(r).model_dump() for r in rows],
        }
    finally:
        db.close()


@mcp.tool()
def search_fitness_equipment(
    keyword: Annotated[
        str | None,
        Field(description="按器材名称或型号模糊搜索关键词，如'跑步机'"),
    ] = None,
    gym_id: Annotated[
        int | None,
        Field(description="按所属健身房ID筛选"),
    ] = None,
    limit: Annotated[
        int,
        Field(description="最多返回条数，默认10，最大30"),
    ] = 10,
) -> dict:
    """搜索校园健身器材。支持按名称、型号、所属健身房筛选，返回器材名称、型号、数量、所属健身房等信息。"""
    limit = min(max(limit, 1), 30)

    db: Session = session_local()
    try:
        query = db.query(FitnessEquipment).filter(FitnessEquipment.status == 1)

        if gym_id is not None:
            query = query.filter(FitnessEquipment.gym_id == gym_id)
        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    FitnessEquipment.name.ilike(kw),
                    FitnessEquipment.spec.ilike(kw),
                    FitnessEquipment.description.ilike(kw),
                )
            )

        total = query.count()
        rows = (
            query
            .order_by(FitnessEquipment.gym_id.asc(), FitnessEquipment.name.asc())
            .limit(limit)
            .all()
        )

        return {
            "total": total,
            "returned": len(rows),
            "items": [
                {
                    **FitnessEquipmentResponse.model_validate(r).model_dump(),
                    "gym_name": r.gym.name if r.gym else None,
                }
                for r in rows
            ],
        }
    finally:
        db.close()


@mcp.tool()
def search_cuisines(
    keyword: Annotated[
        str | None,
        Field(description="按菜品名称、原料、描述模糊搜索关键词，如'鸡肉''辣''清淡'"),
    ] = None,
    canteen: Annotated[
        str | None,
        Field(description="按食堂名称筛选，如'一食堂''二食堂'"),
    ] = None,
    stall: Annotated[
        str | None,
        Field(description="按窗口名称筛选，如''麻辣烫''面食窗口'"),
    ] = None,
    max_price: Annotated[
        int | None,
        Field(description="最高价格（元），只返回价格不高于此值的菜品"),
    ] = None,
    limit: Annotated[
        int,
        Field(description="最多返回条数，默认20，最大50"),
    ] = 20,
) -> dict:
    """搜索校园菜品。支持按关键词、食堂、窗口、价格筛选，返回菜品名称、价格、原料、所在位置等信息。"""
    limit = min(max(limit, 1), 50)

    db: Session = session_local()
    try:
        query = db.query(Cuisine).filter(Cuisine.status == 1)

        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    Cuisine.name.ilike(kw),
                    Cuisine.ingredients.ilike(kw),
                    Cuisine.description.ilike(kw),
                )
            )
        if canteen and canteen.strip():
            query = query.filter(Cuisine.canteen.ilike(f"%{canteen.strip()}%"))
        if stall and stall.strip():
            query = query.filter(Cuisine.stall.ilike(f"%{stall.strip()}%"))
        if max_price is not None and max_price > 0:
            query = query.filter(Cuisine.price <= max_price)

        total = query.count()
        rows = query.order_by(Cuisine.price.asc()).limit(limit).all()

        return {
            "total": total,
            "returned": len(rows),
            "items": [CuisineResponse.model_validate(r).model_dump() for r in rows],
        }
    finally:
        db.close()


@mcp.tool()
def save_cuisine(
    name: Annotated[str, Field(description="菜品名称，如'红烧肉''宫保鸡丁'")],
    canteen: Annotated[str, Field(description="所在食堂，如'一食堂''二食堂'")],
    stall: Annotated[str, Field(description="窗口名称，如'1号窗口''面食窗口'")],
    price: Annotated[int, Field(description="价格（元），整数")],
    ingredients: Annotated[str, Field(description="主要原料，如'五花肉、冰糖、酱油'")],
    description: Annotated[
        str | None,
        Field(description="菜品简介（可选）"),
    ] = None,
    img: Annotated[
        str | None,
        Field(description="菜品图片地址（可选）"),
    ] = None,
) -> dict:
    """新增一道菜品（仅管理员可用）。管理员可通过对话批量导入菜品，逐条调用本工具写入数据库。"""
    admin_id = admin_id_from_authorization(get_http_headers().get("authorization") or get_http_headers().get("Authorization"))

    db: Session = session_local()
    try:
        # 重名校验：同一食堂 + 同一窗口 + 同名菜品视为重复
        dup = (
            db.query(Cuisine)
            .filter(
                Cuisine.name == name.strip(),
                Cuisine.canteen == canteen.strip(),
                Cuisine.stall == stall.strip(),
            )
            .first()
        )
        if dup:
            return {"saved": 0, "duplicated": True, "id": dup.id,
                    "message": f"菜品「{name}」已存在于 {canteen}·{stall}，跳过重复导入"}

        row = Cuisine(
            name=name.strip(),
            canteen=canteen.strip(),
            stall=stall.strip(),
            price=int(price),
            ingredients=ingredients.strip(),
            description=(description or "").strip() or None,
            img=(img or "").strip() or None,
            status=1,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {"saved": 1, "id": row.id, "name": row.name, "created": True}
    finally:
        db.close()


@mcp.tool()
def get_my_goals(
    status: Annotated[
        int | None,
        Field(description="按状态筛选：1进行中 2已完成 0已放弃；不传则返回全部"),
    ] = None,
) -> dict:
    """查询当前登录用户设定的目标，返回目标标题、类型、期望值、截止时间等信息。"""
    user_id = _current_user_id()
    db: Session = session_local()
    try:
        q = db.query(Goal).filter(Goal.user_id == user_id)
        if status is not None:
            q = q.filter(Goal.status == status)
        rows = q.order_by(Goal.id.desc()).all()
        return {
            "total": len(rows),
            "items": [
                {
                    "id": g.id,
                    "title": g.title,
                    "type": g.type,
                    "description": g.description or "",
                    "target_value": g.target_value or "",
                    "deadline": g.deadline or "",
                    "status": g.status,
                }
                for g in rows
            ],
        }
    finally:
        db.close()


@mcp.tool()
def save_goal(
    title: Annotated[str, Field(description="目标标题，如'期末高数考90分'")],
    type: Annotated[
        str,
        Field(description="目标类型：study学习/fitness健身/diet饮食/other其他"),
    ] = "study",
    target_value: Annotated[
        str | None,
        Field(description="期望达成值，如'90分''减脂3kg'；可选"),
    ] = None,
    deadline: Annotated[
        str | None,
        Field(description="截止时间(文本)，如'期末前''一个月后'；可选"),
    ] = None,
    description: Annotated[
        str | None,
        Field(description="目标详细描述；可选"),
    ] = None,
    goal_id: Annotated[
        int | None,
        Field(description="要更新的目标id；不传则新建目标"),
    ] = None,
) -> dict:
    """创建或更新当前用户的目标。与用户讨论确定目标后调用，goal_id 传值表示更新，不传表示新建。"""
    user_id = _current_user_id()
    db: Session = session_local()
    try:
        if goal_id is not None:
            g = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()
            if not g:
                raise ToolError("目标不存在")
            g.title = title
            g.type = type
            g.target_value = target_value
            g.deadline = deadline
            if description is not None:
                g.description = description
            db.commit()
            db.refresh(g)
            return {"id": g.id, "title": g.title, "type": g.type,
                    "target_value": g.target_value or "", "deadline": g.deadline or "",
                    "status": g.status, "updated": True}
        else:
            g = Goal(
                user_id=user_id,
                title=title,
                type=type,
                target_value=target_value,
                deadline=deadline,
                description=description,
                status=1,
            )
            db.add(g)
            db.commit()
            db.refresh(g)
            return {"id": g.id, "title": g.title, "type": g.type,
                    "target_value": g.target_value or "", "deadline": g.deadline or "",
                    "status": g.status, "created": True}
    finally:
        db.close()


@mcp.tool()
def save_daily_tasks(
    task_date: Annotated[str, Field(description="任务日期，格式 YYYY-MM-DD")],
    tasks: Annotated[
        list[dict],
        Field(description="任务列表，每项含 title(标题)、type(类型 study/fitness/diet/other)、time_slot(时间段)、duration(时长)、goal_id(可选，关联目标id)"),
    ],
) -> dict:
    """把 AI 生成的每日计划任务保存到数据库。tasks 是结构化列表，保存成功后返回任务列表。"""
    from app.models.task import Task

    user_id = _current_user_id()
    db: Session = session_local()
    try:
        # 查重：如果该用户该日期已存在任务，说明已经生成过计划，不再重复插入
        existing = db.query(Task).filter(
            Task.user_id == user_id, Task.task_date == task_date
        ).count()
        if existing > 0:
            return {
                "saved": 0,
                "skipped": True,
                "message": f"{task_date} 已存在 {existing} 个任务，已跳过重复生成",
                "items": [],
            }

        created = []
        for item in tasks:
            t = Task(
                user_id=user_id,
                goal_id=item.get("goal_id"),
                task_date=task_date,
                title=item.get("title", ""),
                type=item.get("type", "study"),
                time_slot=item.get("time_slot"),
                duration=item.get("duration"),
                done=0,
            )
            db.add(t)
            created.append(t)
        db.commit()
        for t in created:
            db.refresh(t)
        return {
            "saved": len(created),
            "items": [
                {
                    "id": t.id,
                    "title": t.title,
                    "type": t.type,
                    "time_slot": t.time_slot or "",
                    "duration": t.duration or "",
                }
                for t in created
            ],
        }
    finally:
        db.close()


@mcp.tool()
def get_my_tasks(
    task_date: Annotated[
        str | None,
        Field(description="任务日期 YYYY-MM-DD；不传则返回该用户全部任务"),
    ] = None,
) -> dict:
    """查询当前登录用户的每日任务，返回任务 id、标题、类型、时间段、完成状态等。删除或修改任务前先调用本工具获取任务 id。"""
    from app.models.task import Task

    user_id = _current_user_id()
    db: Session = session_local()
    try:
        q = db.query(Task).filter(Task.user_id == user_id)
        if task_date and task_date.strip():
            q = q.filter(Task.task_date == task_date.strip())
        rows = q.order_by(Task.task_date.asc(), Task.id.asc()).all()
        return {
            "total": len(rows),
            "items": [
                {
                    "id": t.id,
                    "task_date": t.task_date,
                    "title": t.title,
                    "type": t.type,
                    "time_slot": t.time_slot or "",
                    "duration": t.duration or "",
                    "done": t.done,
                }
                for t in rows
            ],
        }
    finally:
        db.close()


@mcp.tool()
def delete_task(
    task_id: Annotated[int, Field(description="要删除的任务 id（来自 get_my_tasks 返回的 id）")],
) -> dict:
    """删除当前登录用户的某个每日任务。删除前应先确认任务存在且属于该用户。"""
    from app.models.task import Task

    user_id = _current_user_id()
    db: Session = session_local()
    try:
        t = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
        if not t:
            raise ToolError("任务不存在或不属于当前用户")
        db.delete(t)
        db.commit()
        return {"deleted": 1, "id": task_id, "title": t.title}
    finally:
        db.close()


@mcp.tool()
def search_exercises(
    keyword: Annotated[
        str | None,
        Field(description="运动名称关键词，如'深蹲''卧推''跑步'；支持英文如'squat'"),
    ] = None,
    category: Annotated[
        str | None,
        Field(description="运动类别：腹部核心/手臂/背部/小腿/有氧心肺/胸部/腿部/肩部（或英文 Abs/Arms/Back/Calves/Cardio/Chest/Legs/Shoulders）"),
    ] = None,
    limit: Annotated[
        int,
        Field(description="最多返回条数，默认10，最大30"),
    ] = 10,
) -> dict:
    """搜索科学运动项目。返回运动名称、类别、目标肌肉、所需器械、动作步骤等（肌肉/类别已翻译为中文）。数据来自 wger 免费运动库。"""
    try:
        result = sport_service.search_exercises(
            keyword=keyword, category=category, limit=limit
        )
        return result
    except Exception as exc:
        raise ToolError(f"查询运动数据失败：{exc}")


@mcp.tool()
def get_exercise_detail(
    exercise_id: Annotated[int, Field(description="运动项目ID（来自 search_exercises 返回的 id）")],
) -> dict:
    """获取单个运动项目的详细动作要领、目标肌肉、所需器械。"""
    try:
        return sport_service.get_exercise_detail(exercise_id)
    except Exception as exc:
        raise ToolError(f"查询运动详情失败：{exc}")


@mcp.tool()
def search_health_foods(
    keyword: Annotated[str, Field(description="食物名称或分类关键词，如'油条''鸡胸肉''谷类'")],
    mode: Annotated[
        int,
        Field(description="搜索模式：0按名称/分类查营养(默认), 1查食品分类, 2按营养含量正序, 3按营养含量倒序"),
    ] = 0,
    num: Annotated[
        int,
        Field(description="返回数量，默认10，最大20"),
    ] = 10,
) -> dict:
    """查询食物营养成分（每100克的热量、蛋白质、脂肪、碳水、膳食纤维、钠、钙、铁、维生素C等）。数据来自天聚数行营养成分表。"""
    try:
        return food_service.search_foods(keyword=keyword, mode=mode, num=num)
    except Exception as exc:
        raise ToolError(f"查询营养数据失败：{exc}")


@mcp.tool()
def analyze_food_image(
    image_base64: Annotated[
        str | None,
        Field(description="食物照片的 base64 编码（不含 data: 前缀）；与 image_url 二选一"),
    ] = None,
    image_url: Annotated[
        str | None,
        Field(description="食物照片的 URL（可为后端相对路径 /uploads/xxx.jpg，也可为完整 http 地址）；与 image_base64 二选一"),
    ] = None,
) -> dict:
    """拍照识别食物并分析热量。调用视觉模型识别图片中的食物和份量，再查营养库换算每项食物的热量/蛋白质/脂肪/碳水，并汇总总热量。"""
    try:
        return food_vision_service.analyze_food_image(
            image_base64=image_base64, image_url=image_url
        )
    except BusinessException as exc:
        raise ToolError(str(exc.message))
    except Exception as exc:
        raise ToolError(f"识别食物失败：{exc}")


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        # 监听地址与连接地址分离：Docker 部署时监听 0.0.0.0，后端仍用 MCP_HOST（容器名）连接
        host=getattr(settings, "MCP_BIND_HOST", "0.0.0.0"),
        port=settings.MCP_PORT,
        path=settings.MCP_PATH,
        log_level="info",
    )
