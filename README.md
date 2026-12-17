# 校园AI助手

校园生活服务 AI 助手，支持微信小程序和 Web 管理端。

## 功能

- 🍜 菜品查询 — 搜索校园食堂菜品
- 📅 课表查询 — 查询个人课表
- 🏋️ 健身房查询 — 搜索校园健身房
- 🔧 器材查询 — 搜索健身器材
- 💬 AI 对话 — 基于 DeepSeek 大模型的智能助手

## 项目结构

```
lab-agent/
├── backend/        # FastAPI 后端 + MCP Server
├── frontend/       # Vue 3 Web 管理端
├── miniprogram/    # 微信小程序
└── lab_agent_backup.sql  # 数据库备份
```

## 快速开始

### 后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirement.txt
cp .env.example .env  # 编辑 .env 填入配置
uvicorn app.main:app --reload
python mcp_server.py   # 另开终端启动 MCP
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

### 小程序

用微信开发者工具打开 `miniprogram/` 目录。

## 部署

详见各目录下的说明文档。
