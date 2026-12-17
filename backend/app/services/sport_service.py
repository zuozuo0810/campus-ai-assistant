"""科学运动数据服务：封装 wger 免费运动库 API + 英文→中文对照翻译。

数据源：https://wger.de/api/v2/ （开源运动数据库，免费无需认证）
"""
import json
import re
import urllib.parse
import urllib.request

from app.config import settings

# wger 运动分类 英文 -> 中文
CATEGORY_ZH = {
    "Abs": "腹部核心",
    "Arms": "手臂",
    "Back": "背部",
    "Calves": "小腿",
    "Cardio": "有氧心肺",
    "Chest": "胸部",
    "Legs": "腿部",
    "Shoulders": "肩部",
}

# 常用肌肉 英文 -> 中文
MUSCLE_ZH = {
    "Biceps brachii": "肱二头肌",
    "Biceps": "肱二头肌",
    "Triceps brachii": "肱三头肌",
    "Triceps": "肱三头肌",
    "Anterior deltoid": "三角肌前束",
    "Deltoid": "三角肌",
    "Pectoralis major": "胸大肌",
    "Chest": "胸肌",
    "Rectus abdominis": "腹直肌",
    "Abs": "腹肌",
    "Obliquus externus": "腹外斜肌",
    "Latissimus dorsi": "背阔肌",
    "Back": "背部",
    "Trapezius": "斜方肌",
    "Quadriceps femoris": "股四头肌",
    "Quads": "股四头肌",
    "Biceps femoris": "股二头肌",
    "Hamstrings": "腘绳肌",
    "Gluteus maximus": "臀大肌",
    "Glutes": "臀部",
    "Gastrocnemius": "腓肠肌",
    "Calves": "小腿",
    "Soleus": "比目鱼肌",
    "Serratus anterior": "前锯肌",
    "Brachialis": "肱肌",
    "Forearm": "前臂",
    "Shoulders": "肩部",
}

# 常用器械 英文 -> 中文
EQUIPMENT_ZH = {
    "Barbell": "杠铃",
    "Dumbbell": "哑铃",
    "Kettlebell": "壶铃",
    "Gym mat": "瑜伽垫",
    "Swiss Ball": "瑞士球",
    "Pull-up bar": "单杠",
    "Bench": "训练凳",
    "Incline bench": "上斜凳",
    "EZ-Bar": "曲杆杠铃",
    "None": "徒手（无器械）",
    "Body weight": "徒手（自重）",
    "Cable": "绳索器械",
    "Machine": "固定器械",
    "Medicine ball": "药球",
    "Resistance band": "弹力带",
    "Foam roll": "泡沫轴",
}


def _http_get(url: str, timeout: int = 10) -> dict:
    """发起 GET 请求并解析 JSON。"""
    req = urllib.request.Request(url, headers={"User-Agent": "campus-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _strip_html(text: str | None) -> str:
    """去除描述中的 HTML 标签，保留纯文本步骤。"""
    if not text:
        return ""
    # 去掉 </li>、</ol> 等标签，换行保留
    text = re.sub(r"</li>", "\n", text)
    text = re.sub(r"</ol>|</ul>|</p>|<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _zh_map(name: str, mapping: dict) -> str:
    """英文名 -> 中文名，找不到则返回原文。"""
    if not name:
        return ""
    # 先精确匹配，再尝试去复数等归一化
    if name in mapping:
        return mapping[name]
    # 大小写不敏感匹配
    for k, v in mapping.items():
        if k.lower() == name.lower():
            return v
    return name


def search_exercises(keyword: str | None = None, category: str | None = None,
                     muscle: str | None = None, limit: int = 10) -> dict:
    """搜索运动项目。返回中文翻译后的结构化结果。

    wger 的 exercise 列表接口不支持按名称搜索，因此这里：
    1. 按 category（分类 id）过滤列表获取 id 列表；
    2. 逐个查 exerciseinfo 详情拿到名称；
    3. 若传了 keyword，本地对名称做模糊匹配过滤。
    """
    limit = min(max(limit, 1), 30)

    # 1. 构建列表查询参数
    params = {"language": "2", "status": "2", "format": "json", "limit": "100"}
    if category:
        cat_id = _category_id(category)
        if cat_id:
            params["category"] = str(cat_id)
    if muscle:
        mus_id = _muscle_id(muscle)
        if mus_id:
            params["muscles"] = str(mus_id)

    url = f"{settings.WGER_BASE_URL}/exercise/?{urllib.parse.urlencode(params)}"
    data = _http_get(url)
    ids = [r["id"] for r in data.get("results", [])]

    # 2. 逐个查详情
    items = []
    kw = (keyword or "").strip().lower()
    for eid in ids:
        if len(items) >= limit:
            break
        try:
            detail = get_exercise_detail(eid)
        except Exception:
            continue
        # 3. 关键词本地匹配（名称包含关键词）
        if kw and kw not in detail["name"].lower():
            continue
        items.append(detail)

    return {
        "total": len(items),
        "items": items,
    }


def _category_id(category_name: str) -> int | None:
    """根据分类（英文或中文名）找分类 id。"""
    data = _http_get(f"{settings.WGER_BASE_URL}/exercisecategory/?format=json")
    for r in data.get("results", []):
        en = r["name"]
        zh = CATEGORY_ZH.get(en, en)
        if category_name.lower() in (en.lower(), zh.lower()):
            return r["id"]
    return None


def _muscle_id(muscle_name: str) -> int | None:
    """根据肌肉名找肌肉 id。"""
    data = _http_get(f"{settings.WGER_BASE_URL}/muscle/?format=json")
    for r in data.get("results", []):
        en = r.get("name_en") or r.get("name", "")
        zh = MUSCLE_ZH.get(en, en)
        if muscle_name.lower() in (en.lower(), zh.lower()):
            return r["id"]
    return None


def get_exercise_detail(exercise_id: int) -> dict:
    """获取单个运动详情（含中文翻译）。"""
    data = _http_get(f"{settings.WGER_BASE_URL}/exerciseinfo/{exercise_id}/?format=json")

    name = ""
    description = ""
    # translations 里 language==2 是英文
    for tr in data.get("translations", []):
        if tr.get("language") == 2:
            name = tr.get("name", "")
            description = tr.get("description", "")
            break
    if not name:
        # 兜底：取任意翻译
        if data.get("translations"):
            name = data["translations"][0].get("name", "")
            description = data["translations"][0].get("description", "")

    category_en = (data.get("category") or {}).get("name", "")
    muscles = [
        _zh_map(m.get("name_en") or m.get("name"), MUSCLE_ZH)
        for m in data.get("muscles", [])
    ]
    muscles_secondary = [
        _zh_map(m.get("name_en") or m.get("name"), MUSCLE_ZH)
        for m in data.get("muscles_secondary", [])
    ]
    equipment = [
        _zh_map(e.get("name"), EQUIPMENT_ZH)
        for e in data.get("equipment", [])
    ]

    return {
        "id": data["id"],
        "name": name,
        "name_zh": name,  # wger 英文数据，名称暂保留英文，由 AI 对话时翻译
        "category": CATEGORY_ZH.get(category_en, category_en),
        "category_en": category_en,
        "muscles": muscles,
        "muscles_secondary": muscles_secondary,
        "equipment": equipment,
        "steps": _strip_html(description),
    }
