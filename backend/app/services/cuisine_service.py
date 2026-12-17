from sqlalchemy import or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.commmon.exceptions import BusinessException
from app.models.cuisine import Cuisine
from app.schemas.cuisine import CuisineCreateRequest, CuisineResponse, CuisineUpdateRequest

def list_cuisines(db: Session, page: int = 1, page_size: int = 10, keywords: str | None = None):
    """菜品的分页列表"""
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10

    query = db.query(Cuisine)
    if keywords and keywords.strip():
        kw = f"%{keywords.strip()}%"
        query = query.filter(
            or_(
                Cuisine.name.ilike(kw),
                Cuisine.ingredients.ilike(kw),
                Cuisine.description.ilike(kw),
                Cuisine.canteen.ilike(kw),
                Cuisine.stall.ilike(kw),
            )
        )

    total = query.count()
    rows = (
        query
        .order_by(Cuisine.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "items": [CuisineResponse.model_validate(row) for row in rows],
    }

def create_cuisines(db: Session, data: CuisineCreateRequest) -> CuisineResponse:
    """新增菜品"""
    # 1. 必填校验
    if not data.name.strip():
        raise BusinessException(message="菜品名称必传")
    if not data.canteen.strip():
        raise BusinessException(message="所属食堂必传")

    # 2. 组装 ORM 对象（字符串统一清洗）
    cuisine = Cuisine(
        name=data.name.strip(),
        ingredients=(data.ingredients or "").strip() or None,
        description=(data.description or "").strip() or None,
        price=data.price,
        stall=(data.stall or "").strip() or None,
        canteen=data.canteen.strip(),
        status=data.status if data.status in (0, 1) else 1,
    )

    # 3. 入库（撞唯一索引时兜底）
    db.add(cuisine)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BusinessException(message="菜品保存失败，请检查字段是否重复")

    db.refresh(cuisine)
    return CuisineResponse.model_validate(cuisine)


def update_cuisines(db: Session, cuisine_id: int, data: CuisineUpdateRequest) -> CuisineResponse:
    """更新菜品"""
    # 1. 查菜品是否存在
    row = db.query(Cuisine).filter(Cuisine.id == cuisine_id).first()
    if not row:
        raise BusinessException(message="菜品不存在")

    # 2. 只取前端实际传了的字段（PATCH 语义）
    payload = data.model_dump(exclude_unset=True)

    # 3. 清洗 name
    if "name" in payload:
        payload["name"] = payload["name"].strip()
        if not payload["name"]:
            raise BusinessException(message="菜品名称不能为空")

    # 4. 清洗 canteen / stall
    if "canteen" in payload:
        payload["canteen"] = payload["canteen"].strip()
        if not payload["canteen"]:
            raise BusinessException(message="所属食堂不能为空")
    if "stall" in payload:
        payload["stall"] = payload["stall"].strip() or None

    # 5. 清洗 description / ingredients（空串归一为 None，兼容 null）
    if "description" in payload:
        desc = payload["description"]
        payload["description"] = desc.strip() or None if desc else None
    if "ingredients" in payload:
        ingredients = payload["ingredients"]
        payload["ingredients"] = ingredients.strip() or None if ingredients else None

    # 6. price 合法性
    if "price" in payload and payload["price"] < 0:
        raise BusinessException(message="价格不能为负数")

    # 7. status 合法性兜底
    if "status" in payload and payload["status"] not in (0, 1):
        payload["status"] = 1

    # 8. 写回 ORM 对象
    for field, value in payload.items():
        setattr(row, field, value)

    db.commit()
    db.refresh(row)
    return CuisineResponse.model_validate(row)


def delete_cuisines(db: Session, cuisine_id: int):
    """删除菜品"""
    row = db.query(Cuisine).filter(Cuisine.id == cuisine_id).first()
    if not row:
        raise BusinessException(message="菜品不存在")
    db.delete(row)
    db.commit()