#!/usr/bin/env bash
# Grok Bot 一键启动：建 venv -> 装依赖 -> 自检 -> 按 PLATFORM 启动对应入口
# 用法：bash run.sh
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  echo "未找到 .env，请先执行：cp .env.example .env ，然后填好密钥。"
  exit 1
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
python3 check_env.py

# 从 .env 读 PLATFORM（默认 telegram）
PLATFORM="${PLATFORM:-$(grep -E '^PLATFORM=' .env | cut -d= -f2 | tr -d '[:space:]')}"
PLATFORM="${PLATFORM:-telegram}"
echo "启动平台：$PLATFORM"
if [ "$PLATFORM" = "telegram" ]; then
  exec python3 bot_telegram.py
elif [ "$PLATFORM" = "discord" ]; then
  exec python3 bot_discord.py
else
  echo "PLATFORM 只能是 telegram 或 discord，当前是 $PLATFORM"
  exit 1
fi
