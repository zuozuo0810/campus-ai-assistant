#!/usr/bin/env python3
"""在服务器上生成 .env.prod：基于已有 .env，自动改写容器环境专用配置。

用法（在 backend 目录下执行）：
    python3 deploy/prepare_env.py

规则：
  - DATABASE_URL 的主机改为容器名 mysql（保留原来的账号密码库名）
  - MCP_HOST 改为容器名 mcp，MCP_BIND_HOST 设为 0.0.0.0
  - 其余密钥（LLM / OCR / 微信 / TianAPI）原样保留
"""
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / ".env"
DST = BASE_DIR / ".env.prod"


def main() -> int:
    if not SRC.exists():
        print(f"[错误] 未找到源文件 {SRC}")
        print("请先把本地 backend/.env 上传到服务器 backend/ 目录")
        return 1

    lines = SRC.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    seen = {"DATABASE_URL": False, "MCP_HOST": False, "MCP_BIND_HOST": False}

    for ln in lines:
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            out.append(ln)
            continue

        if "=" not in stripped:
            out.append(ln)
            continue

        key, _, value = stripped.partition("=")
        key = key.strip()

        # 数据库：把主机换成容器名 mysql
        if key == "DATABASE_URL":
            new_val = re.sub(r"@([^:/]+)", "@mysql", value.strip())
            # 去掉可能残留的端口（容器内用默认 3306）
            new_val = re.sub(r"@mysql:\d+", "@mysql:3306", new_val)
            out.append(f"DATABASE_URL={new_val}")
            seen["DATABASE_URL"] = True
            continue

        # MCP 连接地址：后端用容器名访问 MCP 服务
        if key == "MCP_HOST":
            out.append("MCP_HOST=mcp")
            seen["MCP_HOST"] = True
            continue

        if key == "MCP_BIND_HOST":
            out.append("MCP_BIND_HOST=0.0.0.0")
            seen["MCP_BIND_HOST"] = True
            continue

        out.append(ln)

    # 补齐缺失的容器配置
    extra = []
    if not seen["MCP_HOST"]:
        extra.append("MCP_HOST=mcp")
    if not seen["MCP_BIND_HOST"]:
        extra.append("MCP_BIND_HOST=0.0.0.0")
    if extra:
        out.append("")
        out.append("# 容器部署自动补充")
        out.extend(extra)

    DST.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"[完成] 已生成 {DST}")
    print("关键配置：")
    for ln in out:
        if ln.startswith(("DATABASE_URL", "MCP_HOST", "MCP_BIND_HOST")):
            print("   " + ln)
    print("\n提示：生产环境请把 JWT_SECRET_KEY 换成随机长字符串")
    return 0


if __name__ == "__main__":
    sys.exit(main())
