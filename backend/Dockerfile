FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# 国内服务器使用阿里云 Debian 源；同时兼容新版 deb822 和旧版 sources.list 格式
RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i \
            -e 's|deb.debian.org|mirrors.aliyun.com|g' \
            -e 's|security.debian.org|mirrors.aliyun.com|g' \
            /etc/apt/sources.list.d/debian.sources; \
    fi; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i \
            -e 's|deb.debian.org|mirrors.aliyun.com|g' \
            -e 's|security.debian.org|mirrors.aliyun.com|g' \
            /etc/apt/sources.list; \
    fi; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        pkg-config; \
    rm -rf /var/lib/apt/lists/*

# 依赖单独 COPY，利用 Docker 层缓存，改代码时不必重装依赖
COPY requirement.prod.txt ./
RUN pip install --no-cache-dir --upgrade pip \
        --index-url https://mirrors.aliyun.com/pypi/simple/ \
        --timeout 120 --retries 10 \
    && pip install --no-cache-dir -r requirement.prod.txt \
        --index-url https://mirrors.aliyun.com/pypi/simple/ \
        --timeout 120 --retries 10

COPY . .

RUN mkdir -p /app/uploads

EXPOSE 8000 8001

# 默认启动后端；MCP 服务在 docker-compose 中用 command 覆盖为 mcp_server.py
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
