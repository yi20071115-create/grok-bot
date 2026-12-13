"""调 Grok 的唯一入口：OpenAI 兼容 Chat Completions，base_url 指向 api.x.ai。

两个平台（Telegram / Discord）都调这里，换模型只改 GROK_MODEL。
未调用任何付费 API 做测试；真正发请求只在 bot 收到用户消息后。
"""
from openai import OpenAI

from config import CONFIG


class GrokClient:
    def __init__(self, model: str | None = None, system_prompt: str | None = None):
        self.model = model or CONFIG.grok_model
        self.system_prompt = system_prompt or CONFIG.system_prompt
        # OpenAI SDK + xAI base_url：这是官方推荐的兼容用法
        self._client = OpenAI(
            api_key=CONFIG.xai_api_key,
            base_url=CONFIG.xai_base_url,
            timeout=CONFIG.grok_timeout,
        )
        # history[user_key] = [{"role": "user"/"assistant", "content": ...}, ...]
        self._history: dict[str, list[dict]] = {}

    def ask(self, user_key: str, text: str) -> str:
        """发一轮对话，返回 Grok 的纯文本回复。"""
        history = self._history.setdefault(user_key, [])
        history.append({"role": "user", "content": text})
        # 只保留最近 N 轮，控制 token 花费
        history = history[-CONFIG.max_history_turns * 2:]
        self._history[user_key] = history

        messages = [{"role": "system", "content": self.system_prompt}] + history
        resp = self._client.chat.completions.create(model=self.model, messages=messages)
        reply = (resp.choices[0].message.content or "").strip()
        if reply:
            history.append({"role": "assistant", "content": reply})
            self._history[user_key] = history[-CONFIG.max_history_turns * 2:]
        return reply or "(Grok 返回了空回复)"

    def reset(self, user_key: str) -> None:
        self._history.pop(user_key, None)


# 便捷单例：bot 入口直接 from grok_client import grok 即可
grok = GrokClient()
