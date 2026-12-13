"""部署前自检（不发任何计费请求、不打印密钥）。

检查：Python 版本、必填环境变量是否填了占位符、api.x.ai / 平台 API 是否可达。
用法：python3 check_env.py
注意：api.x.ai /v1/models 无 key 时返回 401 = 网络通、缺鉴权，是预期结果。
"""
import sys
import urllib.request

from config import CONFIG


def _head(url: str, timeout: int = 15) -> str:
    try:
        # 带浏览器 UA：Discord 会挡默认 Python UA（403），带 UA 才能真实反映网络可达性
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}（{e.reason}）"
    except Exception as e:  # noqa: BLE001
        return f"不可达：{e}"


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    print(f"平台 PLATFORM={CONFIG.platform}，模型 GROK_MODEL={CONFIG.grok_model}")
    problems = []
    try:
        CONFIG.validate()
        print("配置：OK（XAI_API_KEY 与平台 Token 均已填，非占位符）")
    except SystemExit as e:
        print(f"配置：{e}")
        problems.append("config")

    print(f"网络 api.x.ai/v1/models：{_head('https://api.x.ai/v1/models')}（无 key 时 401 为预期）")
    print(f"网络 api.telegram.org：{_head('https://api.telegram.org/')}（200/302 均为预期）")
    print(f"网络 discord.com/api：{_head('https://discord.com/api/v10/gateway')}")

    if problems:
        print("\n自检未通过：先按 README 第 5-6 节填好 .env。")
        return 1
    print("\n自检通过：可以运行 bash run.sh 或 python3 bot_telegram.py / bot_discord.py。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
