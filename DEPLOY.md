# 校园 AI 助手 —— 部署上线指南

> 当前状态：服务器（Ubuntu）已有 ✅，域名已有但未备案 ⚠️
> 微信小程序**强制要求 https + 已备案域名**，所以分两个阶段推进。

---

## 一、两个阶段总览

| 阶段 | 目标 | 能否被用户访问 |
|------|------|---------------|
| **阶段 A：现在就做** | 后端部署到服务器，用 `http://服务器IP` 跑起来 | 开发者工具里调试可以（需勾选「不校验合法域名」），真机预览/正式发布不行 |
| **阶段 B：备案通过后** | 配 SSL 证书 → 改域名 → 微信后台配合法域名 → 提交审核 | ✅ 正式可访问 |

**建议你现在就提交备案**（阿里云备案系统，域名和服务器都在阿里云，同一家最省事），备案期间同步做阶段 A，两边并行最省时间。

---

## 二、部署架构

服务器上用 Docker Compose 一键拉起 4 个容器：

```
外网请求 → nginx(80/443) → backend(FastAPI:8000) → MySQL
                                ↓
                            mcp(MCP工具服务:8001，仅内网)
```

- **nginx**：反向代理，备案后负责 HTTPS
- **backend**：FastAPI 后端接口
- **mcp**：MCP 工具服务（课表/菜品/运动/营养/食物识别），只在内网访问
- **mysql**：MySQL 8.0，数据用 Docker 卷持久化

---

## 三、阶段 A：部署到服务器（现在就能做）

### 1. 服务器准备（一次性）

登录服务器执行：

```bash
# 安装 Docker（阿里云服务器可换用阿里云镜像源加速）
curl -fsSL https://get.docker.com | sh
apt-get install -y docker-compose-plugin

# 验证
docker --version
docker compose version
```

**安全组放行端口**（阿里云控制台 → 安全组）：
- `80`（HTTP，必须）
- `443`（HTTPS，备案后启用）
- `8000`（可选，想直接暴露后端时开；走 nginx 则不必）

### 2. 上传代码到服务器

在本机（Windows）把整个 `backend` 目录传到服务器，例如 `/opt/lab-agent/backend`：

```bash
# 方式一：scp（在本机 Git Bash / PowerShell 执行）
scp -r D:/work/course/lab-agent/backend root@你的服务器IP:/opt/lab-agent/

# 方式二：用 FileZilla / WinSCP 图形化上传，更简单
```

**重要**：`backend/.env` 必须一起上传（里面是各种密钥），但**不要**把它提交到 git。

### 3. 一键部署

```bash
cd /opt/lab-agent/backend
chmod +x deploy/deploy.sh
./deploy/deploy.sh
```

脚本会自动完成：生成 `.env.prod` → 构建镜像 → 启动 4 个容器 → 等待数据库 → 导入数据 → 健康检查。

首次构建镜像约需 5～15 分钟（依赖较多），耐心等待。

### 4. 验证后端是否跑起来

```bash
# 在服务器上
curl http://127.0.0.1:8000/
# 返回 {"Hello":"World"} 即正常

# 在你本机浏览器访问（确认外网可达）
# http://你的服务器IP
```

### 5. 导入现有数据（可选）

如果想把本机的菜品/课表/用户数据带到服务器：

```bash
# ① 在本机执行，生成 SQL 文件
cd D:/work/course/lab-agent/backend
./.venv/Scripts/python.exe deploy/export_db.py
# 产物：deploy/db_dump.sql

# ② 把 db_dump.sql 上传到服务器 backend/deploy/ 目录
# ③ 在服务器导入
docker exec -i campus_mysql mysql -uroot -pLabAgent2026 lab_agent < deploy/db_dump.sql
```

> 若不导入，后端启动时会自动建表（`Base.metadata.create_all`），只是没有初始数据。

### 6. 小程序临时调试（备案未过时的方案）

改 `miniprogram/app.js` 第 4 行：

```js
baseUrl: 'http://你的服务器IP',   // 临时用 IP，备案后换成 https://api.你的域名
```

并在微信开发者工具右上角 **「详情」→「本地设置」** 勾选 **「不校验合法域名、web-view、TLS 版本以及 HTTPS 证书」**。

这样就能在开发者工具和真机预览里调试了（真机预览也要开这个选项）。

---

## 四、阶段 B：备案通过后正式上线

### 1. 申请 SSL 证书

阿里云控制台 → SSL 证书 → 免费证书（DV）→ 申请，验证域名后下载 **nginx 版本**，得到：
- `fullchain.pem`（证书链）
- `privkey.pem`（私钥）

放到服务器：`backend/deploy/nginx/ssl/` 目录。

### 2. 启用 HTTPS

```bash
cd /opt/lab-agent/backend

# ① 启用 HTTPS 配置
mv deploy/nginx/conf.d/ssl.conf.example deploy/nginx/conf.d/ssl.conf
# 编辑 ssl.conf，把 server_name 改成你的实际域名

# ② 开放 443 端口：编辑 docker-compose.yml，取消 443 端口与 ssl 卷的注释
#      - "443:443"
#      - ./deploy/nginx/ssl:/etc/nginx/ssl

# ③ 重启 nginx
docker compose up -d nginx
```

### 3. 微信后台配置服务器域名

登录 [微信公众平台](https://mp.weixin.qq.com) → 开发 → 开发管理 → 开发设置 → 服务器域名：

- **request 合法域名**：`https://api.你的域名`
- **uploadFile 合法域名**：`https://api.你的域名`（拍照上传食物要用）
- **socket 合法域名**：如无 WebSocket 可留空

> ⚠️ 域名必须已备案，否则保存不了；一个月只能修改 5 次，谨慎操作。

### 4. 改小程序线上地址

`miniprogram/app.js`：

```js
baseUrl: 'https://api.你的域名',
```

然后在开发者工具**取消勾选**「不校验合法域名」，重新编译验证。

### 5. 提交审核发布

1. 开发者工具点「上传」，填版本号与备注
2. 微信公众平台 → 版本管理 → 提交审核
3. 审核通过（通常 1～7 天）后点「发布」

审核前需要准备：小程序名称、图标、简介、类目（建议选「教育 → 教育信息服务」或「工具 → 效率」），以及**主体认证**（个人主体部分类目受限，企业主体更全）。

---

## 五、运维常用命令

```bash
cd /opt/lab-agent/backend

docker compose ps              # 查看服务状态
docker compose logs -f backend # 看后端日志
docker compose logs -f mcp     # 看 MCP 服务日志
docker compose restart backend # 重启后端
docker compose up -d --build   # 改代码后重新构建并启动
docker compose down            # 停止并移除容器（数据卷保留）
```

MCP 服务之前出现过进程挂掉导致「加载课表工具失败」的问题，现已配置 `restart: always`，容器异常退出会自动重启。

---

## 六、安全提醒

- `.env` / `.env.prod` **绝不能提交到 git**（含所有密钥）。确认 `.gitignore` 已忽略。
- 部署后请修改默认 MySQL 密码（`docker-compose.yml` 里 `MYSQL_ROOT_PASSWORD`，默认 `LabAgent2026`）。
- 生产环境把 `.env.prod` 里的 `JWT_SECRET_KEY` 换成随机 32 位以上字符串。
- 服务器安全组只开放必要端口（80/443），MySQL 3306 不要对外暴露。

---

## 七、常见问题

**Q：MCP 服务连不上，报「加载课表工具失败」**
```bash
docker compose logs -f mcp
docker compose restart mcp
```
确认 `.env.prod` 里 `MCP_HOST=mcp`、`MCP_BIND_HOST=0.0.0.0`。

**Q：容器起来了但接口 502**
大概率是后端还在启动或连不上数据库，看日志：`docker compose logs -f backend`

**Q：数据库连不上**
确认 `.env.prod` 的 `DATABASE_URL` 主机是 `mysql`（容器名），不是 `127.0.0.1`。

**Q：微信小程序仍报域名不合法**
域名必须已备案 + 已配置到微信后台「服务器域名」，且是 https。IP 地址不行。
