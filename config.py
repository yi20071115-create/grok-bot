"""配置加载：只读 .env / 环境变量，缺 key 时明确报错，绝不打印密钥本身。"""
import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # 未装 python-dotenv 时直接读系统环境变量


def _is_placeholder(v: str | None) -> bool:
    if not v:
        return True
    return "REPLACE_ME" in v or v.strip() in ("xai-...", "123456:REPLACE_ME")


@dataclass
class Config:
    xai_api_key: str = field(default_factory=lambda: os.getenv("XAI_API_KEY", ""))
    grok_model: str = field(default_factory=lambda: os.getenv("GROK_MODEL", "grok-4.7"))
    xai_base_url: str = field(default_factory=lambda: os.getenv("XAI_BASE_URL", "https://api.x.ai/v1"))
    platform: str = field(default_factory=lambda: os.getenv("PLATFORM", "telegram").lower())
    telegram_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    discord_token: str = field(default_factory=lambda: os.getenv("DISCORD_BOT_TOKEN", ""))
    system_prompt: str = field(
        default_factory=lambda: os.getenv("SYSTEM_PROMPT", "You are a helpful assistant. Answer concisely.")
    )
    max_history_turns: int = field(default_factory=lambda: int(os.getenv("MAX_HISTORY_TURNS", "10")))
    grok_timeout: int = field(default_factory=lambda: int(os.getenv("GROK_TIMEOUT", "60")))
    allowed_user_ids: set[int] = field(default_factory=set)

    def __post_init__(self) -> None:
        raw = os.getenv("ALLOWED_USER_IDS", "").strip()
        if raw:
            self.allowed_user_ids = {int(x) for x in raw.split(",") if x.strip().isdigit()}

    def validate(self) -> None:
        """部署前校验：只报缺了哪一项，不输出密钥值。"""
        missing = []
        if _is_placeholder(self.xai_api_key):
            missing.append("XAI_API_KEY（console.x.ai 创建的 API Key）")
        if self.platform == "telegram" and _is_placeholder(self.telegram_token):
            missing.append("TELEGRAM_BOT_TOKEN（@BotFather /newbot 得到）")
        elif self.platform == "discord" and _is_placeholder(self.discord_token):
            missing.append("DISCORD_BOT_TOKEN（Discord Developer Portal 得到）")
        elif self.platform not in ("telegram", "discord"):
            missing.append(f"PLATFORM 只能是 telegram 或 discord，当前是 {self.platform!r}")
        if missing:
            raise SystemExit(
                "配置缺失，请先 cp .env.example .env 并填好：\n- " + "\n- ".join(missing)
            )

    def is_allowed(self, user_id: int | None) -> bool:
        if not self.allowed_user_ids:
            return True  # 未设白名单时放行（不推荐，见 README）
        return user_id in self.allowed_user_ids


CONFIG = Config()
