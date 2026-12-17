import logging
from datetime import date
from typing import Literal

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent
from pydantic import SecretStr

from app.commmon.exceptions import BusinessException
from app.config import settings
from app.schemas.chat import ChatMessage

logger = logging.getLogger(__name__)

# ---------- 1. 模型客户端 ----------
def _build_agent() -> ChatOpenAI:
    """根据配置创建模型客户端，此时还不发送任何请求"""
    api_key = settings.LLM_API_KEY
    if isinstance(api_key, SecretStr):
        api_key = api_key.get_secret_value()
    if not api_key or not str(api_key).strip():
        raise BusinessException(message="未配置 LLM_API_KEY，请先填写模型密钥")

    return ChatOpenAI(
        model=settings.LLM_MODEL_NAME,
        base_url=settings.LLM_BASE_URL,
        api_key=api_key,
        temperature=0.3,
        timeout=30,
        max_retries=2,
        # 关闭思考模式：thinking 下 temperature 不生效，且响应更慢
        extra_body={"thinking": {"type": "disabled"}},
    )

# ---------- 2. MCP 工具 ----------
def _mcp_url() -> str:
    path = settings.MCP_PATH or "/mcp"
    if not path.startswith("/"):
        path = "/" + path
    return f"http://{settings.MCP_HOST}:{settings.MCP_PORT}{path}"

async def _load_cp_tools(authorization: str) -> list:
    """加载绑定本次 JWT 的 MCP 工具，只拿工具定义，选哪个工具由 Agent 决定"""
    auth = (authorization or "").strip()
    if not auth.lower().startswith("bearer "):
        auth = f"Bearer {auth}"

    client = MultiServerMCPClient(
        {
            "campus": {  # 本地连接别名，必须与 get_tools 的 server_name 一致
                "transport": "streamable_http",
                "url": _mcp_url(),
                "headers": {"Authorization": auth},
            }
        }
    )

    try:
        return await client.get_tools(server_name="campus")
    except Exception as exc:
        logger.exception("加载 campus MCP 工具失败")
        raise BusinessException(message="加载课表工具失败，请检查 MCP 服务和后端日志") from exc

# ---------- 3. 消息组装与结果提取 ----------
def _system_prompt() -> str:
    return """你是校园智能助手，使用中文回答。
今天是 {today}。将"明天""这周三"等相对日期换算成 YYYY-MM-DD。
本周按周一至周日计算；日期含义不明确时，先询问用户。

可用工具：
1. get_my_schedules — 查询当前登录用户自己的课表。参数 weekday 为可选的星期几(1=周一~7=周日)；不传则查询全部课表。返回星期、节次、开始时间、课程名、地点。
2. search_cuisines — 搜索校园菜品。支持按关键词（菜品名/原料/描述）、食堂名称、窗口名称、最高价格筛选，返回菜品名称、价格、原料、所在食堂和窗口等信息。
3. save_cuisine — 新增一道菜品到数据库（仅管理员可用）。参数 name(菜品名)、canteen(食堂)、stall(窗口)、price(价格，整数)、ingredients(主要原料)、description(可选)、img(可选)。
3. search_gyms — 搜索校园健身房。支持按名称、位置模糊搜索，返回健身房名称、位置、容量、开放时段等信息。
4. search_fitness_equipment — 搜索校园健身器材。支持按名称、型号、所属健身房筛选，返回器材名称、型号规格、数量、所属健身房等信息。
5. get_my_goals — 查询当前登录用户设定的目标，返回目标标题、类型、期望值、截止时间。
6. save_goal — 创建或更新目标。参数 title(标题)、type(study/fitness/diet/other)、target_value(期望值，可选)、deadline(截止时间，可选)、description(描述，可选)、goal_id(要更新的目标id，可选，不传则新建)。
7. save_daily_tasks — 把生成的每日计划任务保存到数据库。参数 task_date(日期) 和 tasks(任务列表，每项含 title/type/time_slot/duration/goal_id)。
7a. get_my_tasks — 查询当前用户的每日任务。参数 task_date(可选，YYYY-MM-DD，不传查全部)。返回任务 id、标题、类型、时间段、完成状态。
7b. delete_task — 删除当前用户的某个每日任务。参数 task_id(任务id，来自 get_my_tasks)。删除前先调用 get_my_tasks 确认任务存在。
8. search_exercises — 搜索科学运动项目。参数 keyword(运动名关键词，可选)、category(类别，如'有氧心肺''腿部'，可选)、limit(条数)。返回运动名称、类别、目标肌肉、所需器械、动作步骤（肌肉/类别已翻译为中文）。
9. get_exercise_detail — 获取单个运动项目详情。参数 exercise_id(来自 search_exercises 返回的 id)。返回动作要领、目标肌肉、器械等。
10. search_health_foods — 查询食物营养成分。参数 keyword(食物名/分类关键词，必填)、mode(0按名称查营养/1查分类/2营养正序/3倒序)、num(条数)。返回每100克的热量、蛋白质、脂肪、碳水、膳食纤维、钠、钙、铁、维生素C等。
11. analyze_food_image — 拍照识别食物并分析热量。参数 image_url(图片URL，如 /uploads/xxx.jpg) 或 image_base64(图片base64)。返回识别出的食物清单、每项食物的份量、热量/蛋白质/脂肪/碳水，以及总热量估算。

回答规则：
1. 查询信息时必须调用对应工具，只根据本轮工具返回的数据回答。
2. 查询课表时：查询某一天传 weekday；查询一周可获取全部课表再按星期筛选。
3. 查询菜品时：根据用户意图选择合适的筛选参数（keyword/canteen/stall/max_price），尽量返回多样化的结果。
4. 查询健身房时：根据用户意图选择 keyword 参数。
5. 查询器材时：根据用户意图选择 keyword 和 gym_id 参数。
6. 工具结果含 error 时说明查询失败，不能将失败解释成"没有课程"或"没有菜品"。
7. 正常返回且没有符合条件的结果时，如实说明。
8. 列出菜品时包含名称、价格、原料、食堂和窗口信息。
9. 列出健身房时包含名称、位置、容量、开放时段信息。
10. 列出器材时包含名称、型号、数量、所属健身房信息。
11. 列出课表时包含星期、节次、课程和地点，并按星期、节次排序。
12. 生成每日计划时：先调用 get_my_schedules 获取当天（或目标日）的课表，再调用 get_my_goals 获取目标，据此安排学习/健身/饮食任务，避开上课时间；计划应具体到时间段和时长；生成后调用 save_daily_tasks 保存，并告诉用户已保存。注意：如果同一天已经生成过计划，save_daily_tasks 会自动跳过重复保存，此时应告诉用户"这一天的计划已经存在了"，不要反复重复生成。
13. 与用户制定目标时：先和用户确认目标的具体内容（标题、类型、期望值、截止时间），信息充分后调用 save_goal 创建或更新目标，并告诉用户已保存；用户想修改已有目标时，先 get_my_goals 找到目标 id，再用 save_goal 带 goal_id 更新。
13a. 用户想删除某个任务时：先调用 get_my_tasks 找到对应任务（可按日期筛选，或根据用户描述匹配标题），拿到任务 id 后调用 delete_task 删除，并告诉用户已删除；若找不到匹配任务，先和用户确认是哪一条，不要随意删除。
14. 用户咨询运动/健身时（如"怎么练胸""减脂做什么运动""深蹲怎么做"）：调用 search_exercises 按关键词或类别搜索；需要详细动作要领时再用 get_exercise_detail 查详情；回答时列出运动名称、目标肌肉、所需器械和分步动作要领。
15. 用户咨询饮食营养时（如"鸡胸肉热量多少""减脂吃什么"）：调用 search_health_foods 查询；回答时列出每100克的热量、蛋白质、脂肪、碳水等关键营养；若工具返回 error（说明营养接口未配置），如实告知用户该功能暂不可用。
16. 用户发来食物照片并询问热量/营养时：调用 analyze_food_image（传图片URL或base64）识别食物并分析热量；回答时列出识别出的每样食物、估算份量、每项热量/蛋白质/脂肪/碳水，以及总热量估算；若识别失败或图片里没有食物，如实说明。
17. 管理员要求导入/新增菜品时：先向用户确认每条菜品的关键信息（名称、食堂、窗口、价格、原料），信息齐全后逐条调用 save_cuisine 写入；批量导入时逐条调用，全部完成后汇总"已导入 X 条、跳过重复 Y 条"；若用户是普通学生请求新增菜品，说明只有管理员可以导入菜品。
18. 闲聊直接回答；没有实时查询工具的事情，应说明无法查询。
"""

def _build_messages(
    history: list[ChatMessage], question: str
) -> list[BaseMessage]:
    """按历史对话构建模型请求，当前问题追加在末尾。
    兼容 history 中的元素为 ChatMessage 对象或 {"role","content"} 字典。
    """
    message_types = {"user": HumanMessage, "assistant": AIMessage}
    messages: list[BaseMessage] = []
    for item in history:
        # 兼容 dict 与对象两种形式
        if isinstance(item, dict):
            role = item.get("role")
            content = item.get("content", "")
        else:
            role = getattr(item, "role", None)
            content = getattr(item, "content", "")
        message_cls = message_types.get(role)
        if message_cls is None:
            continue  # 其他角色（如 system）直接跳过
        messages.append(message_cls(content=content))
    messages.append(HumanMessage(content=question))
    return messages

def _read_result(messages: list[BaseMessage]) -> dict:
    """
    从 Agent 最终消息中提取回答与本次调用过的工具名。
    返回 {"answer": str, "tools_used": list[str]}
    """
    last_message = messages[-1] if messages else None

    # 只接受最后一条“无工具调用”的助手消息
    final_tool_calls = last_message.tool_calls if isinstance(last_message, AIMessage) else None
    if not isinstance(last_message, AIMessage) or (final_tool_calls and len(final_tool_calls) > 0):
        raise BusinessException(message="助手未生成最终回答，请重新提问")

    # content 可能是纯字符串，也可能是文本块列表，统一拍平成字符串
    content = last_message.content
    if isinstance(content, str):
        answer = content.strip()
    else:
        answer = "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
        ).strip()

    if not answer:
        raise BusinessException(message="助手未生成最终回答，请重新提问")

    # ToolCall 在较新版本中是 dict（带 "name" 键），旧版本中是对象（.name 属性）
    def _tool_call_name(call):
        if isinstance(call, dict):
            return call.get("name", "")
        return getattr(call, "name", "")

    # 同一工具重复调用时按首次出现顺序去重
    tools_used = list(dict.fromkeys(
        _tool_call_name(call)
        for message in messages
        if isinstance(message, AIMessage) and message.tool_calls
        for call in message.tool_calls
    ))

    return {"answer": answer, "tools_used": tools_used}
# ---------- 4. 主入口 ----------
async def ask(
    question: str,
    history: list[ChatMessage] | None,
    authorization: str,
    summary: str = "",
    facts: str = "",
) -> dict:
    if not question or not question.strip():
        raise BusinessException(message="问题不能为空")
    history = history or []

    # 1. 模型 + 工具
    model = _build_agent()
    tools = await _load_cp_tools(authorization)
    if not tools:
        raise BusinessException(
            message="MCP 未返回任何可用的 tool，请检查 MCP 服务和后端日志"
        )

    # 2. 系统提示放最前，关键事实 + 长期摘要 + 历史 + 本轮问题在后
    system_prompt = _system_prompt().format(today=date.today().isoformat())
    if facts and facts.strip():
        system_prompt += (
            "\n\n【用户关键事实（硬信息，优先级最高，务必遵守）】\n"
            + facts.strip()
        )
    if summary and summary.strip():
        system_prompt += (
            "\n\n【用户长期记忆摘要，来自历史对话，可参考但以当前对话为准】\n"
            + summary.strip()
        )
    input_messages: list[BaseMessage] = [
        SystemMessage(content=system_prompt)
    ]
    input_messages.extend(_build_messages(history, question))

    # 3. 编排并调用
    agent = create_react_agent(model, tools)
    try:
        result = await agent.ainvoke(
            {"messages": input_messages},
            config={"recursion_limit": settings.AGENT_RECURSION_LIMIT},
        )
    except GraphRecursionError as exc:
        logger.exception("Agent 达到了递归上限")
        raise BusinessException(message="本次处理步骤过多，请缩小问题范围重试") from exc
    except BusinessException:
        raise  # 密钥缺失、MCP 无工具等业务异常原样透传
    except Exception as exc:
        logger.exception("模型调用失败")
        raise BusinessException(message="模型调用失败，请检查模型服务和后端日志") from exc

    # 4. 只统计本轮新增消息里的工具调用
    new_messages = result["messages"][len(input_messages):]
    return _read_result(new_messages)


# ---------- 5. 长期记忆摘要 ----------
async def generate_summary(previous_summary: str, new_history: list[dict]) -> str:
    """把已有摘要 + 新一段对话增量合并成新的摘要，复用当前 LLM。

    previous_summary: 已有摘要（可能为空字符串）
    new_history: 需要并入摘要的这段对话（[{"role","content"}, ...]）
    """
    model = _build_agent()
    lines = []
    if previous_summary and previous_summary.strip():
        lines.append(f"已有的对话摘要：\n{previous_summary.strip()}")
    dialogue = "\n".join(
        f"{m['role']}: {m['content']}" for m in new_history
    )
    lines.append(f"新增的对话：\n{dialogue}")

    prompt = (
        "你是一个记忆整理助手。请把「已有的对话摘要」和「新增的对话」合并成一份新的对话摘要，"
        "要求：\n"
        "1. 保留用户的重要信息：名字、偏好、目标、健康/健身/饮食/学习相关的关键信息、做过的决定；\n"
        "2. 保留重要的事实和结论，删除寒暄和重复内容；\n"
        "3. 用简洁的中文分点叙述，控制在 300 字以内；\n"
        "4. 只输出摘要本身，不要任何解释或前后缀。\n\n"
        + "\n\n".join(lines)
    )

    try:
        resp = await model.ainvoke([HumanMessage(content=prompt)])
        content = resp.content
        if isinstance(content, str):
            return content.strip()
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
        ).strip()
    except Exception as exc:
        logger.exception("生成对话摘要失败")
        # 摘要失败不阻断主流程，返回原摘要兜底
        return previous_summary


async def generate_facts(previous_facts: str, new_history: list[dict]) -> str:
    """从新增对话中提取/更新关键事实（结构化硬信息），复用当前 LLM。

    关键事实是摘要容易漏掉的硬信息：姓名、目标、过敏、偏好等。
    采用「已有事实 + 新对话」合并，保底不动已记录的事实。
    """
    model = _build_agent()
    dialogue = "\n".join(
        f"{m['role']}: {m['content']}" for m in new_history
    )
    lines = []
    if previous_facts and previous_facts.strip():
        lines.append(f"已记录的关键事实：\n{previous_facts.strip()}")
    lines.append(f"新增的对话：\n{dialogue}")

    prompt = (
        "你是一个关键事实提取助手。请从对话中提取并维护用户的「关键事实」，"
        "这些是摘要容易遗漏的硬信息，要求：\n"
        "1. 只提取明确的、可长期复用的硬事实，例如：姓名、年级/专业、"
        "健身/运动目标、饮食偏好与忌口（含过敏）、学习目标、重要约定或决定；\n"
        "2. 用简洁的中文分点列出，格式如「- 类别：内容」；\n"
        "3. 已有事实里若与新对话冲突，以新对话为准并更新；否则保留；\n"
        "4. 不确定或闲聊内容不要记录；\n"
        "5. 只输出事实清单本身，不要任何解释或前后缀。\n\n"
        + "\n\n".join(lines)
    )

    try:
        resp = await model.ainvoke([HumanMessage(content=prompt)])
        content = resp.content
        if isinstance(content, str):
            return content.strip()
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
        ).strip()
    except Exception as exc:
        logger.exception("提取关键事实失败")
        # 失败兜底返回原事实，不阻断主流程
        return previous_facts


# ---------- 6. 流式对话 ----------
async def agent_stream(
    question: str,
    history: list[ChatMessage] | None,
    authorization: str,
    summary: str = "",
    facts: str = "",
):
    """
    流式对话生成器：逐 token 输出 + 工具调用事件。
    前端通过 SSE 接收，type=token 逐字显示，type=tool 提示正在查课表。
    """
    if not question or not question.strip():
        raise BusinessException(message="问题不能为空")
    history = history or []

    model = _build_agent()
    tools = await _load_cp_tools(authorization)
    if not tools:
        raise BusinessException(message="MCP 未返回任何可用的 tool，请检查 MCP 服务")

    system_prompt = _system_prompt().format(today=date.today().isoformat())
    if facts and facts.strip():
        system_prompt += (
            "\n\n【用户关键事实（硬信息，优先级最高，务必遵守）】\n"
            + facts.strip()
        )
    if summary and summary.strip():
        system_prompt += (
            "\n\n【用户长期记忆摘要，来自历史对话，可参考但以当前对话为准】\n"
            + summary.strip()
        )
    input_messages: list[BaseMessage] = [
        SystemMessage(content=system_prompt)
    ]
    input_messages.extend(_build_messages(history, question))

    agent = create_react_agent(model, tools)

    try:
        async for event in agent.astream_events(
            {"messages": input_messages},
            config={"recursion_limit": settings.AGENT_RECURSION_LIMIT},
            version="v2",
        ):
            kind = event.get("event")

            # LLM 输出的 token
            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                token = getattr(chunk, "content", "")
                if token:
                    yield {"type": "token", "content": token}

            # Agent 调用了工具
            elif kind == "on_tool_start":
                tool_name = event.get("name", "")
                yield {"type": "tool", "name": tool_name}

    except GraphRecursionError:
        logger.exception("Agent 达到递归上限（流式）")
        raise BusinessException(message="本次处理步骤过多，请缩小问题范围重试")
    except Exception as exc:
        logger.exception("流式对话失败")
        raise BusinessException(message="对话服务暂时不可用") from exc