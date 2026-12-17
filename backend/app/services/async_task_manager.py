"""进程内异步任务管理器。

用于解决「视觉模型识别耗时 2~3 分钟，而微信小程序请求超时上限 60 秒」的矛盾：
- 提交任务后立即返回 task_id
- 后台线程执行耗时识别
- 前端轮询结果

说明：当前后端为单进程 uvicorn 部署（无 --workers），进程内 dict 即可安全共享状态。
若未来升级为多 worker / 多实例，需改为 Redis 或数据库存储。
"""

import threading
import time
import uuid
from typing import Any, Callable

# task_id -> {"status": "pending|running|success|failed", "result": Any, "error": str, "created_at": float}
_tasks: dict[str, dict[str, Any]] = {}
_lock = threading.Lock()

# 任务结果最多保留 10 分钟，之后清理，避免内存泄漏
_TASK_TTL_SECONDS = 600


def _cleanup_expired() -> None:
    """清理过期任务。"""
    now = time.time()
    expired = [tid for tid, t in _tasks.items() if now - t["created_at"] > _TASK_TTL_SECONDS]
    for tid in expired:
        _tasks.pop(tid, None)


def submit_task(fn: Callable[[], Any]) -> str:
    """提交一个后台任务，返回 task_id。"""
    with _lock:
        _cleanup_expired()
        task_id = uuid.uuid4().hex
        _tasks[task_id] = {
            "status": "pending",
            "result": None,
            "error": None,
            "created_at": time.time(),
        }

    def _run() -> None:
        with _lock:
            if task_id in _tasks:
                _tasks[task_id]["status"] = "running"
        try:
            result = fn()
            with _lock:
                if task_id in _tasks:
                    _tasks[task_id]["status"] = "success"
                    _tasks[task_id]["result"] = result
        except Exception as exc:  # noqa: BLE001
            with _lock:
                if task_id in _tasks:
                    _tasks[task_id]["status"] = "failed"
                    _tasks[task_id]["error"] = str(exc)

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return task_id


def get_task(task_id: str) -> dict[str, Any] | None:
    """查询任务状态。"""
    with _lock:
        return _tasks.get(task_id)
