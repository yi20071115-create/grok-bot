"""Discord 入口（discord.py 2.x）。

用法：填好 .env 后 python3 bot_discord.py
触发方式：私信任意文字、服务器里 @bot、或斜杠命令 /ask <问题>、/new
⚠️ 部署前必须在 Discord Developer Portal → 你的 Application → Bot →
   Privileged Gateway Intents → 打开 MESSAGE CONTENT INTENT，否则 bot 读不到消息内容。
   还要把 bot 邀进服务器（OAuth2 → URL Generator → 勾 bot + applications.commands）。
"""
import discord
from discord.ext import commands

from config import CONFIG
from grok_client import grok

intents = discord.Intents.default()
intents.message_content = True  # 读消息正文必需，Portal 里也要打开

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Discord bot 已登录：{bot.user}（模型 {CONFIG.grok_model}），/ask 提问，@我也能聊。")
    try:
        await bot.tree.sync()
    except Exception as e:  # noqa: BLE001
        print(f"同步斜杠命令失败（不影响 @/私信）：{e}")


@bot.tree.command(name="ask", description="向 Grok 提问")
async def ask(interaction: discord.Interaction, question: str):
    user = interaction.user
    if not CONFIG.is_allowed(user.id):
        await interaction.response.send_message("抱歉，这个 bot 暂不对你开放。", ephemeral=True)
        return
    await interaction.response.defer()
    try:
        reply = grok.ask(f"discord:{user.id}", question)
    except Exception as e:  # noqa: BLE001
        await interaction.followup.send(f"调用 Grok 失败：{e}")
        return
    # Discord 单条 2000 字符，分段发
    for i in range(0, len(reply), 2000):
        await interaction.followup.send(reply[i:i + 2000] or "(空回复)")


@bot.tree.command(name="new", description="清空本轮对话上下文")
async def new_chat(interaction: discord.Interaction):
    grok.reset(f"discord:{interaction.user.id}")
    await interaction.response.send_message("已清空上下文，可以开始新话题了。", ephemeral=True)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    # 私信：直接回；服务器：只有 @bot 时才回
    is_dm = isinstance(message.channel, discord.DMChannel)
    mentioned = bot.user in message.mentions
    if not (is_dm or mentioned):
        return
    if not CONFIG.is_allowed(message.author.id):
        await message.channel.send("抱歉，这个 bot 暂不对你开放。")
        return
    text = message.content.replace(f"<@{bot.user.id}>", "").strip()
    if not text:
        return
    async with message.channel.typing():
        try:
            reply = grok.ask(f"discord:{message.author.id}", text)
        except Exception as e:  # noqa: BLE001
            await message.channel.send(f"调用 Grok 失败：{e}")
            return
    for i in range(0, len(reply), 2000):
        await message.channel.send(reply[i:i + 2000] or "(空回复)")
    await bot.process_commands(message)


def main() -> None:
    CONFIG.validate()
    bot.run(CONFIG.discord_token)


if __name__ == "__main__":
    main()
