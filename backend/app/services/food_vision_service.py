"""拍照识别食物并分析热量：视觉模型识别照片里的食物 → 查 TianAPI 营养库。

流程：
1. 调用视觉模型（LongCat-2.5-Preview，OpenAI 兼容格式）识别图片中的食物，
   返回食物清单（名称 + 大致份量估计）。
2. 对每个食物调用 food_service.search_foods 查询营养数据。
3. 汇总每项食物的热量、蛋白质、脂肪、碳水，并给出总热量估算。

视觉模型配置（.env）：
  OCR_BASE_URL  / OCR_API_KEY / OCR_MODEL_NAME
"""
import base64
import json
import logging

import httpx

from app.commmon.exceptions import BusinessException
from app.config import settings
from app.services import food_service
from app.services.food_name_normalizer import normalize_food_name

logger = logging.getLogger(__name__)


def _cfg(key: str, default: str | None = None):
    return getattr(settings, key, None) or default


def _resolve_image(image_base64: str | None, image_url: str | None) -> str:
    """返回 data URL 或 http(s) URL 形式的图片地址。"""
    if image_base64 and image_base64.strip():
        raw = image_base64.strip()
        if raw.startswith("data:image"):
            return raw
        # 根据 base64 头部字节推断图片格式，避免 jpeg/png 标记错误导致接口 400
        import base64 as _b64
        try:
            head = _b64.b64decode(raw[:32] + "=" * (-len(raw[:32]) % 4))
        except Exception:
            head = b""
        if head.startswith(b"\x89PNG"):
            mime = "image/png"
        elif head.startswith(b"\xff\xd8"):
            mime = "image/jpeg"
        elif head.startswith(b"GIF"):
            mime = "image/gif"
        elif head.startswith(b"RIFF") and head[8:12] == b"WEBP":
            mime = "image/webp"
        else:
            mime = "image/jpeg"
        return f"data:{mime};base64,{raw}"
    if image_url and image_url.strip():
        url = image_url.strip()
        # 相对路径（/uploads/xxx.jpg）：视觉模型在公网无法回源访问容器内网地址，
        # 改为在后端本地读取文件转 base64，避免内网可达性问题。
        if url.startswith("/"):
            return _local_path_to_data_url(url)
        return url
    raise BusinessException(message="请提供要识别的图片")


def _local_path_to_data_url(path: str) -> str:
    """把后端本地相对路径（如 /uploads/xxx.jpg）读成 data URL，供视觉模型直接消费。"""
    import base64 as _b64
    from pathlib import Path as _Path
    from app.config import UPLOAD_DIR

    # 去掉开头的 /，映射到 uploads 目录
    rel = path.lstrip("/")
    # 兼容 /uploads/xxx 与 /xxx 两种写法
    if rel.startswith("uploads/"):
        rel = rel[len("uploads/"):]
    full = _Path(UPLOAD_DIR) / rel

    if not full.exists():
        raise BusinessException(message=f"图片文件不存在：{path}")

    data = full.read_bytes()
    ext = full.suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    mime = mime_map.get(ext, "image/jpeg")
    return f"data:{mime};base64,{_b64.b64encode(data).decode()}"


def _vision_configured() -> bool:
    base = _cfg("OCR_BASE_URL") or _cfg("LLM_BASE_URL")
    key = _cfg("OCR_API_KEY") or _cfg("LLM_API_KEY")
    model = _cfg("OCR_MODEL_NAME") or _cfg("LLM_MODEL_NAME")
    return bool(base and key and model)


def recognize_foods(image_base64: str | None, image_url: str | None) -> list[dict]:
    """识别图片中的食物，返回 [{name, amount(份量估计)}] 列表。"""
    if not _vision_configured():
        raise BusinessException(message="未配置视觉模型，无法识别图片")

    base_url = _cfg("OCR_BASE_URL") or _cfg("LLM_BASE_URL")
    api_key = _cfg("OCR_API_KEY") or _cfg("LLM_API_KEY")
    model = _cfg("OCR_MODEL_NAME") or _cfg("LLM_MODEL_NAME")

    image = _resolve_image(image_base64, image_url)

    prompt = (
        "你是一名营养师。请识别这张图片中的所有食物，"
        "并估算每样食物的大致份量（克数）。\n"
        "请只输出 JSON 数组，不要输出任何其他文字，格式如下：\n"
        '[{"name": "米饭", "amount": 200}]\n'
        "字段说明：name 为食物名称（用中文通用名，如米饭、鸡腿、炒青菜）；"
        "amount 为估算重量，单位克，数字类型。\n"
        "如果图片里没有食物或无法识别，输出空数组 []。"
    )

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.1,
    }

    url = (base_url or "").rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        resp = httpx.post(url, json=payload, headers=headers, timeout=300)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.exception("视觉模型调用失败")
        raise BusinessException(message=f"图片识别失败（HTTP {exc.response.status_code}）") from exc
    except httpx.HTTPError as exc:
        logger.exception("视觉模型网络错误")
        raise BusinessException(message="图片识别服务不可用，请稍后重试") from exc

    content = resp.json()["choices"][0]["message"]["content"]
    items = _extract_json(content)

    result = []
    for it in items:
        name = str(it.get("name") or "").strip()
        if not name:
            continue
        try:
            amount = int(it.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0
        result.append({"name": name, "amount": amount})

    if not result:
        raise BusinessException(message="未能从图片中识别出食物，请换一张更清晰的照片")

    return result


def analyze_food_image(image_base64: str | None, image_url: str | None) -> dict:
    """完整流程：识别食物 → 查营养 → 汇总热量。"""
    foods = recognize_foods(image_base64, image_url)

    items = []
    total_calories = 0.0
    recognized_names = []

    for f in foods:
        name = f["name"]
        amount = f["amount"] or 100  # 未估算出份量时按 100g 计
        recognized_names.append(name)

        # 查营养库：归一化后选候选词依次查，命中即停。
        # 候选顺序已是「原词 → 精确映射词 → 核心词」，第一个通常是命中率最高的；
        # 配合 food_service 的限流重试，避免无效调用打爆 TianAPI 限流窗口。
        nutrition = {}
        matched_name = None
        for candidate in normalize_food_name(name):
            result = food_service.search_foods(candidate, mode=0, num=1)
            items_found = result.get("items") or []
            if not items_found:
                continue
            nutrition = result
            matched_name = items_found[0].get("name") or candidate
            break
        nutr = (nutrition.get("items") or [{}])[0] if nutrition.get("items") else {}

        # 归一化数值（每100g）
        def _num(v):
            try:
                return float(v)
            except (TypeError, ValueError):
                return 0.0

        per100 = {
            "calories": _num(nutr.get("calories")),
            "protein": _num(nutr.get("protein")),
            "fat": _num(nutr.get("fat")),
            "carbs": _num(nutr.get("carbs")),
        }

        # 按份量换算
        ratio = amount / 100.0
        item_cal = round(per100["calories"] * ratio, 1)

        items.append({
            "name": name,
            "matched_name": matched_name or name,  # 实际命中的营养库词条名（归一化后）
            "amount": amount,
            "matched": bool(nutr),
            "per100g": {
                "calories": per100["calories"],
                "protein": per100["protein"],
                "fat": per100["fat"],
                "carbs": per100["carbs"],
            },
            "estimated": {
                "calories": item_cal,
                "protein": round(per100["protein"] * ratio, 1),
                "fat": round(per100["fat"] * ratio, 1),
                "carbs": round(per100["carbs"] * ratio, 1),
            },
        })
        total_calories += item_cal

    return {
        "recognized": recognized_names,
        "items": items,
        "total_calories": round(total_calories, 1),
        "matched_count": sum(1 for i in items if i["matched"]),
        "total_count": len(items),
    }


def _extract_json(text: str) -> list:
    """从模型输出里稳健地提取 JSON 数组。"""
    if not text:
        return []
    text = text.strip()
    import re
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("[")
        end = text.rfind("]")
        if start == -1 or end == -1 or end <= start:
            return []
        try:
            parsed = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return []

    if isinstance(parsed, list):
        return [x for x in parsed if isinstance(x, dict)]
    return []
