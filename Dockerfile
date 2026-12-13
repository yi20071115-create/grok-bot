# 可选：容器化部署。本机目前未装 Docker，先用 venv 方式跑；装好 Docker 后再用它。
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY config.py grok_client.py bot_telegram.py bot_discord.py check_env.py ./
# 密钥不要写进镜像：运行时用 --env-file .env 或 docker-compose 传入
CMD ["python", "bot_telegram.py"]
