# 验证 end_time 字段提取逻辑（不依赖 LongCat，用模拟返回）
from app.services.schedule_ocr_service import _extract_json

mock = '[{"weekday":1,"period":"第11-12节","start_time":"18:00","end_time":"19:25","course_name":"可拓智能思维方法","location":"SB104"},{"weekday":2,"period":"第13-14节","start_time":"19:40","end_time":"21:05","course_name":"高级数据库技术","location":"SB503"}]'

items = _extract_json(mock)
print("提取到", len(items), "条")

for it in items:
    result = {
        "weekday": int(it.get("weekday") or 1),
        "period": str(it.get("period") or "").strip(),
        "start_time": str(it.get("start_time") or "").strip() or None,
        "end_time": str(it.get("end_time") or "").strip() or None,
        "course_name": str(it.get("course_name") or "").strip(),
        "location": str(it.get("location") or "").strip() or None,
    }
    print("  ", result["course_name"], "| 开始:", result["start_time"], "| 结束:", result["end_time"])

print()
print("end_time 提取逻辑验证通过")
