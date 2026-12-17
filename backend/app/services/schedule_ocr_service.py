"""拍照识别课表：调用可配置的视觉模型解析课表图片为结构化课程列表。

说明：
- 当前 LLM 走 DeepSeek 纯文本模型，官方 API 不支持图片输入。
- 因此本模块支持通过 env 配置一个支持视觉的模型端点（OCR_BASE_URL / OCR_API_KEY / OCR_MODEL_NAME）。
- 未配置视觉模型时，返回明确的错误提示，前端引导用户改用手动录入。
"""

import base64
import json
import logging
import re

import httpx

from app.commmon.exceptions import BusinessException
from app.config import settings

logger = logging.getLogger(__name__)


def _cfg(key: str, default: str | None = None):
    return getattr(settings, key, None) or default


def _resolve_image(image_base64: str | None, image_url: str | None) -> str:
    """返回 data URL 或 http(s) URL 形式的图片地址。"""
    if image_base64 and image_base64.strip():
        raw = image_base64.strip()
        if raw.startswith("data:image"):
            return raw
        return f"data:image/png;base64,{raw}"
    if image_url and image_url.strip():
        url = image_url.strip()
        # 相对路径（/uploads/xxx.jpg）：视觉模型在公网无法回源访问容器内网地址，
        # 改为在后端本地读取文件转 base64。
        if url.startswith("/"):
            return _local_path_to_data_url(url)
        return url
    raise BusinessException(message="请提供课表图片")


def _local_path_to_data_url(path: str) -> str:
    """把后端本地相对路径（如 /uploads/xxx.jpg）读成 data URL，供视觉模型直接消费。"""
    import base64 as _b64
    from pathlib import Path as _Path
    from app.config import UPLOAD_DIR

    rel = path.lstrip("/")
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


def parse_schedule_image(data) -> list[dict]:
    """解析课表图片，返回 [{weekday, period, start_time, course_name, location}] 列表。"""
    ocr_base_url = _cfg("OCR_BASE_URL") or _cfg("LLM_BASE_URL")
    ocr_api_key = _cfg("OCR_API_KEY") or _cfg("LLM_API_KEY")
    ocr_model = _cfg("OCR_MODEL_NAME") or _cfg("LLM_MODEL_NAME")

    # DeepSeek 官方纯文本模型不支持图片输入，避免发出注定失败的请求
    if "deepseek.com" in (ocr_base_url or ""):
        raise BusinessException(
            message="当前模型不支持图片识别，请改用手动录入，或配置视觉模型后重试"
        )

    image = _resolve_image(data.image_base64, data.image_url)

    prompt = (
        "你是一张大学课表截图。请提取其中所有课程，按以下 JSON 数组格式输出，"
        "不要输出任何其他文字，只输出 JSON：\n"
        '[{"weekday": 1, "period": "第1-2节", "start_time": "08:00", "end_time": "09:40", '
        '"course_name": "高等数学", "location": "教1-201"}]\n'
        "字段说明：weekday 取值 1~7（1=周一，7=周日）；period 为节次；"
        "start_time 为开始时间 HH:MM（若无则留空字符串）；"
        "end_time 为结束时间 HH:MM（若图片中明确标注了结束时间则提取，"
        "没有标注则留空字符串，不要根据节次自行推算）；"
        "course_name 为课程名；location 为上课地点（若无则留空字符串）。\n"
        "若图片不是课表或无法识别，输出空数组 []。"
    )

    payload = {
        "model": ocr_model,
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

    url = (ocr_base_url or "").rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {ocr_api_key}", "Content-Type": "application/json"}

    try:
        # 视觉模型识别复杂课表耗时波动大（实测 116~169 秒），需给足余量
        resp = httpx.post(url, json=payload, headers=headers, timeout=300)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.exception("视觉模型调用失败")
        raise BusinessException(message=f"图片识别失败（HTTP {exc.response.status_code}）") from exc
    except httpx.HTTPError as exc:
        logger.exception("视觉模型网络错误")
        raise BusinessException(message="图片识别服务不可用，请改用手动录入") from exc

    content = resp.json()["choices"][0]["message"]["content"]
    items = _extract_json(content)

    if not items:
        raise BusinessException(message="未能从图片中识别出课程，请改用手动录入")

    # 规整字段
    result = []
    for it in items:
        result.append({
            "weekday": int(it.get("weekday") or 1),
            "period": str(it.get("period") or "").strip(),
            "start_time": str(it.get("start_time") or "").strip() or None,
            "end_time": str(it.get("end_time") or "").strip() or None,
            "course_name": str(it.get("course_name") or "").strip(),
            "location": str(it.get("location") or "").strip() or None,
        })
    # 过滤掉课程名为空的项
    result = [r for r in result if r["course_name"]]
    return result


def _extract_json(text: str) -> list:
    """从模型输出里稳健地提取 JSON 数组。"""
    if not text:
        return []
    text = text.strip()
    # 去掉 markdown 代码块包裹
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # 尝试截取第一个 [ ... ] 段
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
    if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
        return [x for x in parsed["items"] if isinstance(x, dict)]
    return []
