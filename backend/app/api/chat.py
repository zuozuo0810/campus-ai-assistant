import json
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.commmon.response import ResponseModel
from app.dependence.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import agent_service
from app.services import chat_history_service

router = APIRouter(prefix="/chat", tags=["AI 对话"])


class SummaryUpdate(BaseModel):
    content: str = Field(description="新的摘要内容")


class FactsUpdate(BaseModel):
    content: str = Field(description="新的关键事实内容")


def _load_memory(db: Session, user_id: int) -> tuple[str, str, list[dict]]:
    """加载长期记忆（摘要 + 关键事实）+ 短期记忆（最近 10 条原始对话）"""
    summary = chat_history_service.load_summary(db, user_id)
    facts = chat_history_service.load_facts(db, user_id)
    history = chat_history_service.load_history(db, user_id)
    return summary, facts, history


async def _maybe_summarize(db: Session, user_id: int) -> None:
    """保存消息后，若新增对话达到阈值，则把「已有摘要 + 增量对话」合并成新摘要，
    并同步更新关键事实。只取增量对话，不重新拉取全部历史。
    """
    last_id = chat_history_service.load_summary_last_id(db, user_id)
    new_dialogue = chat_history_service.history_since(db, user_id, last_id)

    if len(new_dialogue) < chat_history_service.SUMMARY_THRESHOLD:
        return

    previous = chat_history_service.load_summary(db, user_id)
    new_summary = await agent_service.generate_summary(previous, new_dialogue)

    previous_facts = chat_history_service.load_facts(db, user_id)
    new_facts = await agent_service.generate_facts(previous_facts, new_dialogue)

    # 记录本次摘要覆盖到的最新消息 id
    new_last_id = chat_history_service.history_last_id(db, user_id)
    chat_history_service.save_summary(db, user_id, new_summary, last_message_id=new_last_id)
    chat_history_service.save_facts(db, user_id, new_facts)


@router.post("/ask")
async def chat_ask(
    body: ChatResponse,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """AI 对话入口：长期摘要 + 关键事实 + 最近对话 + 提问 → 返回回答和调用过的工具"""
    authorization = request.headers.get("authorization", "")

    # 云端记忆：长期摘要 + 关键事实 + 最近 10 条原始对话
    summary, facts, history = _load_memory(db, current_user.id)

    result = await agent_service.ask(
        question=body.question,
        history=history,
        summary=summary,
        facts=facts,
        authorization=authorization,
    )

    # 保存本轮问答
    chat_history_service.save_message(db, current_user.id, "user", body.question)
    chat_history_service.save_message(db, current_user.id, "assistant", result.get("answer", ""))

    # 达到阈值则更新长期摘要
    await _maybe_summarize(db, current_user.id)

    return ResponseModel.success(data=result)


@router.get("/history")
async def chat_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """返回当前用户的云端对话历史"""
    history = chat_history_service.load_history(db, current_user.id)
    return ResponseModel.success(data={"history": history})


@router.delete("/history")
async def clear_chat_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """清空当前用户的云端对话历史"""
    deleted = chat_history_service.clear_history(db, current_user.id)
    return ResponseModel.success(data={"deleted": deleted})


# ---------- 长期记忆（摘要）接口 ----------

@router.get("/summary")
async def get_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """查看当前用户的长期记忆摘要"""
    summary = chat_history_service.load_summary(db, current_user.id)
    return ResponseModel.success(data={"summary": summary})


@router.put("/summary")
async def update_summary(
    body: SummaryUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """手动修改当前用户的长期记忆摘要"""
    chat_history_service.save_summary(db, current_user.id, body.content)
    summary = chat_history_service.load_summary(db, current_user.id)
    return ResponseModel.success(data={"summary": summary})


@router.delete("/summary")
async def clear_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """清空当前用户的长期记忆摘要"""
    deleted = chat_history_service.clear_summary(db, current_user.id)
    return ResponseModel.success(data={"deleted": deleted})


# ---------- 关键事实接口 ----------

@router.get("/facts")
async def get_facts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """查看当前用户的结构化关键事实"""
    facts = chat_history_service.load_facts(db, current_user.id)
    return ResponseModel.success(data={"facts": facts})


@router.put("/facts")
async def update_facts(
    body: FactsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """手动修改当前用户的结构化关键事实"""
    chat_history_service.save_facts(db, current_user.id, body.content)
    facts = chat_history_service.load_facts(db, current_user.id)
    return ResponseModel.success(data={"facts": facts})


@router.post("/stream")
async def stream(
    body: ChatRequest,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    # 在生成器外提前加载记忆，避免流式期间 Session 已关闭
    authorization = request.headers.get("Authorization") or ""
    summary, facts, history = _load_memory(db, current_user.id)
    user_id = current_user.id

    async def events():
        answer_parts: list[str] = []
        tools_used: list[str] = []

        try:
            async for evt in agent_service.agent_stream(
                question=body.question,
                history=history,
                summary=summary,
                facts=facts,
                authorization=authorization,
            ):
                if evt["type"] == "token":
                    answer_parts.append(evt["content"])
                    payload = {"type": "token", "content": evt["content"]}
                elif evt["type"] == "tool":
                    if evt["name"] not in tools_used:
                        tools_used.append(evt["name"])
                    payload = {"type": "tool", "name": evt["name"]}
                else:
                    continue
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            answer = "".join(answer_parts)
            # 保存本轮问答
            chat_history_service.save_message(db, user_id, "user", body.question)
            chat_history_service.save_message(db, user_id, "assistant", answer)

            payload = {
                "type": "done",
                "answer": answer,
                "tools_used": tools_used,
            }
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            # 达到阈值则更新长期摘要（放在 done 之后，避免阻塞用户等待）
            await _maybe_summarize(db, user_id)
        except Exception as exc:
            payload = {"type": "error", "message": "对话服务暂时不可用"}
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
