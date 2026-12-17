"""健康饮食数据服务：封装天聚数行 TianAPI 营养成分表接口。

数据源：https://apis.tianapi.com/nutrient/index
需要注册天聚数行账号获取 API Key，配置到 .env 的 TIANAPI_KEY。
未配置 key 时，相关工具会返回明确提示。

TianAPI 返回字段映射（每 100 克）：
  rl   热量(大卡)   dbz 蛋白质(g)   zf 脂肪(g)   shhf 碳水化合物(g)
  ssxw 膳食纤维(g)  na 钠(mg)      gai 钙(mg)    tie 铁(mg)
  vc   维生素C(mg)  name 食物名    type 食品分类
"""
import urllib.parse
import urllib.request

from app.config import settings


def is_configured() -> bool:
    return bool(settings.TIANAPI_KEY and settings.TIANAPI_KEY.strip())


import time as _time

# 天聚数行 TianAPI 免费版约「每 3 次查询触发一次频率超限，约 3 秒后恢复」。
# 为缓解限流：进程内做简单节流（相邻请求至少间隔 _MIN_INTERVAL 秒），
# 并在遇到「频率超限」时等待 _RATE_LIMIT_WAIT 秒后重试（最多 _MAX_RETRY 次）。
_MIN_INTERVAL = 0.6   # 相邻请求最小间隔（秒），避免连续打爆限流窗口
_RATE_LIMIT_WAIT = 3.0  # 触发限流后的等待时间（实测约 3 秒后恢复）
_MAX_RETRY = 2
_last_request_ts = 0.0


def _throttle():
    """进程内简单节流：确保相邻请求间隔 >= _MIN_INTERVAL。"""
    global _last_request_ts
    now = _time.time()
    gap = now - _last_request_ts
    if gap < _MIN_INTERVAL:
        _time.sleep(_MIN_INTERVAL - gap)
    _last_request_ts = _time.time()


def search_foods(keyword: str, mode: int = 0, num: int = 10) -> dict:
    """查询食物营养成分。mode: 0按名称/分类查营养, 1查分类, 2营养正序, 3营养倒序。

    内置节流 + 限流重试，降低天聚数行免费版「每 3 次查询限流」的影响。
    """
    if not is_configured():
        return {
            "error": "饮食营养接口未配置。请先到天聚数行(tianapi.com)注册并申请「营养成分表」接口，"
                     "将 API Key 填入后端 .env 的 TIANAPI_KEY 后重启服务。",
            "items": [],
        }

    params = {
        "key": settings.TIANAPI_KEY,
        "word": keyword,
        "mode": str(mode),
        "num": str(min(max(num, 1), 20)),
    }
    url = f"https://apis.tianapi.com/nutrient/index?{urllib.parse.urlencode(params)}"

    import json

    def _do_request():
        _throttle()
        req = urllib.request.Request(url, headers={"User-Agent": "campus-agent/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    # 带限流重试的请求
    data = None
    for attempt in range(_MAX_RETRY + 1):
        try:
            data = _do_request()
            break
        except Exception:
            # 网络异常等，退避后重试
            if attempt < _MAX_RETRY:
                _time.sleep(_RATE_LIMIT_WAIT)
                continue
            return {"error": "饮食营养接口请求失败", "items": []}

    if data is None:
        return {"error": "饮食营养接口请求失败", "items": []}

    if data.get("code") != 200:
        msg = data.get("msg", "查询失败")
        # 频率超限：等待后重试
        if "频率" in msg or "超限" in msg or "频繁" in msg:
            if _MAX_RETRY > 0:
                _time.sleep(_RATE_LIMIT_WAIT)
                return search_foods(keyword, mode=mode, num=num)
            return {"error": msg, "items": []}
        return {"error": msg, "items": []}

    result = data.get("result") or {}
    # 实际返回结构是 result.list（数组），也可能是单条 dict
    raw_items = result.get("list") if isinstance(result, dict) else result
    if not raw_items:
        return {"error": "没有查询到相关食物", "items": []}
    if isinstance(raw_items, dict):
        raw_items = [raw_items]

    normalized = []
    for it in raw_items:
        normalized.append({
            "name": it.get("name", ""),
            "category": it.get("type", ""),
            "calories": it.get("rl"),       # 热量 大卡/100g
            "protein": it.get("dbz"),       # 蛋白质 g
            "fat": it.get("zf"),            # 脂肪 g
            "carbs": it.get("shhf"),        # 碳水 g
            "fiber": it.get("ssxw"),        # 膳食纤维 g
            "sodium": it.get("la"),         # 钠 mg
            "calcium": it.get("gai"),       # 钙 mg
            "iron": it.get("tie"),          # 铁 mg
            "vc": it.get("vc"),             # 维生素C mg
        })

    return {"total": len(normalized), "items": normalized}
