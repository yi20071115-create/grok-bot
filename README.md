# Grok Bot — 部署骨架（前期准备）

> 状态：**骨架已搭好，未填任何真实密钥，未调用任何付费 API。**
> 选定 Telegram 或 Discord 后，填 3 样东西就能跑。调研日期：2026-12-08。

## 1. 这台云电脑实测环境（2026-12-08）

| 项目 | 结果 |
|---|---|
| OS | Ubuntu 24.04.5 LTS，x86_64，内核 7.0.0-44-generic |
| CPU / 内存 / 磁盘 | 4 核 / 7.7 GiB（实测当时可用仅约 400 MiB，注意内存偏紧）/ 150 GB 磁盘，约 149 GB 空闲 |
| Python | 3.12.3，pip 24.0，`python3 -m venv` 可用 |
| Node.js | v24.22.1，npm 10.9.4 |
| Git | 2.43.0 |
| Docker | ❌ **未安装**（`docker: command not found`）。本骨架默认不用 Docker；如需容器化，先装 Docker 再用 `Dockerfile` |
| 网络 | `api.x.ai` 可达：`GET https://api.x.ai/v1/models` 无 key 时返回 **401**（这是预期：网络通、缺鉴权）；`api.telegram.org` 302 可达；`discord.com/api` 200 可达；PyPI 200 可达 |

结论：**直接用 Python venv + polling 方式跑最省事，不需要 Docker、不需要公网域名/HTTPS。**

## 2. xAI Grok API（截至 2026-12-08 的调研）

- 官方入口：`https://console.x.ai`（开户、充值、建 API Key）；文档：`https://docs.x.ai`
- Base URL：`https://api.x.ai/v1`，**OpenAI 兼容**：把 OpenAI SDK 的 `base_url` 改成它、换模型名即可；也支持 Responses API（`POST /v1/responses`）和官方 `xai-sdk`。
- **API 与 X / SuperGrok 订阅分开计费**：订阅不抵 API 费用，API 是预付费、按 token 计费，官方页面未列免费额度，部署前请在 Console 确认余额。
- 工具调用（联网搜索、代码执行等）可能另收费（有资料称约 $5/1000 次），默认不要开。

### 模型（以 `docs.x.ai` 为准，部署前再核对一次）

| 模型 ID | 上下文 | 价格（每 1M tokens，短 prompt <200K） | 适用 |
|---|---|---|---|
| `grok-4.7` | 500K | 输入 $2.00 / 缓存输入 $0.50 / 输出 $6.00 | **旗舰、默认推荐**：聊天、代码、Agent。推理强度 low/medium/high（默认）/xhigh |
| `grok-4.6` / `grok-4.5` | 500K | 同上 $2 / $6 | 上一代旗舰 |
| `grok-4.3` | **1M** | 输入 $1.25 / 缓存 $0.20 / 输出 $2.50 | **便宜 + 大上下文**：量大、简单任务首选 |
| `grok-4.20-0309-reasoning` / `-non-reasoning` / `-multi-agent-0309` | 1M | $1.25 / $2.50 | 推理/多 Agent 变体 |
| `grok-build-0.1` | 256K | 输入 $1.00 / 输出 $2.00 | 代码向 |

注意：
- prompt ≥ 200K tokens 时，**整单按约 2 倍计费**。
- 旧名字别再用：`grok-4-0709`、`grok-4-fast-*`、`grok-3` 等已于 2026-05-15 退役，请求会被**静默重定向到 `grok-4.3` 并按 4.3 计费**——跑得通不等于跑的是你以为的模型。
- 本骨架默认 `grok-4.7`，想省钱把 `.env` 里的 `GROK_MODEL` 改成 `grok-4.3` 即可。

## 3. Telegram vs Discord 对比

|  | Telegram（⭐ 推荐起步） | Discord |
|---|---|---|
| 需要的 token | ① xAI API Key（`XAI_API_KEY`，`console.x.ai` 建）② Telegram Bot Token（手机上找 `@BotFather` → `/newbot`，免费、即时） | ① xAI API Key ② Discord Bot Token（[Discord Developer Portal](https://discord.com/developers/applications) 建 Application → Bot → Reset Token；**必须手动开启 Message Content Intent**，否则 bot 读不到消息内容） |
| 接入难度 | 最低。BotFather 1 分钟出 token；`python-telegram-bot` v22，**长轮询（polling）** 即可，无需域名/HTTPS/端口 | 中等。除 token 外还要：建服务器、邀 bot 进服务器（`bot` + `applications.commands` 权限）、开 Intent、同步 slash 命令 |
| 部署方式 | 本机/云电脑 `python bot_telegram.py` 常驻即可；想上生产再用 webhook + 域名 | 同样 `python bot_discord.py` 常驻；无 webhook 需求，但依赖 Discord Gateway 长连接 |
| 用户体验 | 私聊/群聊都方便，手机端最顺；单条消息上限 4096 字符（骨架已做自动分段） | 适合已有 Discord 社群的场景；支持 slash 命令 `/ask`，群内 @ 提及触发 |
| 风险点 | 泄露 token 可被任何人冒用 bot；务必用 `ALLOWED_USER_IDS` 白名单先只给自己用 | 同上；另注意 Discord 对 bot 的消息频率/权限更严格，Intent 关了会“假死” |

**推荐：先上 Telegram。** 两个 token 都免费即时可得、无需域名、无需 Intent 开关，半小时内能跑通第一句话。

## 4. 目录结构

```
grok-bot/
├── README.md               # 本文件
├── .env.example            # 配置模板（复制为 .env 后填真实值；.env 永不提交）
├── .gitignore
├── requirements.txt        # Python 依赖
├── config.py               # 读 .env / 环境变量，缺 key 时明确报错（不打印密钥）
├── grok_client.py          # 调 Grok 的唯一入口（OpenAI 兼容 Chat Completions）
├── bot_telegram.py         # Telegram 入口：/start /help /new + 私聊/群聊回复
├── bot_discord.py          # Discord 入口：@提及/私信 + /ask 斜杠命令
├── check_env.py            # 部署前自检：环境变量、网络、模型名（不发真实请求计费）
├── run.sh                  # 一键：建 venv → 装依赖 → 自检 → 按 PLATFORM 启动
├── Dockerfile              # 可选：Docker 未装时不用它
├── docker-compose.yml      # 可选：同上
└── systemd/
    └── grok-bot-telegram.service   # 可选：开机自启模板（需按实际路径改）
```

两个平台入口共用 `grok_client.py`，切换平台不用改模型调用逻辑。

## 5. 还需要用户提供的 3 样东西

1. **`XAI_API_KEY`**：在 `console.x.ai` 注册、充值后创建的 API Key（形如 `xai-...`）。**不要发在聊天里**，填进本机 `.env` 即可。
2. **平台 Token 二选一**（先选一个就行）：
   - Telegram：`TELEGRAM_BOT_TOKEN`（`@BotFather` → `/newbot` 得到，形如 `123456:ABC-DEF...`）
   - Discord：`DISCORD_BOT_TOKEN`（Developer Portal 建 Bot 得到）+ 把 bot 邀进你的服务器，并开启 **Message Content Intent**
3. **选平台 + 选模型**：`PLATFORM=telegram` 或 `discord`；`GROK_MODEL=grok-4.7`（默认）或 `grok-4.3`（省钱）。以及可选的 `ALLOWED_USER_IDS`（你的 Telegram/Discord 用户数字 ID，先只允许自己，防止陌生人刷你的 API 账单）。

## 6. 部署步骤（拿到 3 样东西后）

```bash
cd ~/workspace/grok-bot
cp .env.example .env
# 用编辑器填 .env：XAI_API_KEY、TELEGRAM_BOT_TOKEN 或 DISCORD_BOT_TOKEN、PLATFORM
nano .env

bash run.sh        # 自动建 venv、装依赖、自检、启动
# 或手动：
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 check_env.py
python3 bot_telegram.py    # 或 python3 bot_discord.py
```

- 前台跑通后，按 `Ctrl+C` 停掉，改用常驻方式：`nohup python3 bot_telegram.py > bot.log 2>&1 &`，或按 `systemd/grok-bot-telegram.service` 模板做开机自启（需把 `User=`/`WorkingDirectory=` 改成实际用户和路径）。
- 测试：Telegram 里给 bot 发一句话，应收到 Grok 回复；`/new` 清空上下文。
- 费用控制：先在 Console 设好预算/充值上限；`ALLOWED_USER_IDS` 只放自己；长对话定期 `/new`。

## 7. 安全提醒

- `.env` 已在 `.gitignore` 中，**永远不要把真实 key 提交到 git、截图发群、贴到聊天记录**。
- key 一旦泄露：立刻去 `console.x.ai` / BotFather / Discord Portal 轮换（revoke 后重建）。
- 本骨架不存储聊天记录到磁盘（上下文只在内存里，重启即清），不收集任何个人信息。
