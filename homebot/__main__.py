import asyncio
import logging
import time

import discord
from discord import app_commands

from .config import Config, load_config
from .ledger import LedgerService
from .router import HELP, run_tool, select_tool

LOG = logging.getLogger("homebot")
MENTIONS = discord.AllowedMentions.none()


class HomeBot(discord.Client):
    def __init__(self, config: Config):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.guild_messages = True
        intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=MENTIONS)
        self.settings = config
        self.tree = app_commands.CommandTree(self)
        self.last_message = 0.0
        self.tool_lock = asyncio.Lock()
        self.ledger = LedgerService(config.ledger) if config.ledger else None

        @self.tree.command(name="ping", description="디스코드 봇 연결 확인")
        async def ping(interaction: discord.Interaction):
            await self.reply_command(interaction, "ping")

        @self.tree.command(name="status", description="서버 CPU, RAM, 디스크, 온도, 가동 시간 조회")
        async def status(interaction: discord.Interaction):
            await self.reply_command(interaction, "status")

        @self.tree.command(name="temperature", description="CPU 온도 조회")
        async def temperature(interaction: discord.Interaction):
            await self.reply_command(interaction, "temperature")

        @self.tree.command(name="help", description="사용 가능한 명령 확인")
        async def help_command(interaction: discord.Interaction):
            await self.reply_command(interaction, "help")

        if self.ledger:

            @self.tree.command(
                name="가계부연동",
                description="자산포트폴리오 연동 코드로 알림용 웹훅을 만들고 주소를 받습니다",
            )
            @app_commands.describe(code="웹 설정 > 디스코드 연동에서 발급한 코드")
            @app_commands.rename(code="코드")
            async def ledger_link(interaction: discord.Interaction, code: str):
                await self.link_ledger(interaction, code)

    async def setup_hook(self):
        guild = discord.Object(id=self.settings.guild_id)
        self.tree.copy_global_to(guild=guild)
        commands = await self.tree.sync(guild=guild)
        LOG.info("서버 전용 슬래시 명령 %d개 등록", len(commands))

    async def close(self):
        if self.ledger:
            await self.ledger.close()
        await super().close()

    async def on_ready(self):
        LOG.info("Discord 연결 완료: %s", self.user)

    async def run_readonly(self, name: str):
        if self.tool_lock.locked():
            return "다른 요청을 처리 중입니다. 잠시 후 다시 시도해 주세요."
        async with self.tool_lock:
            try:
                return await asyncio.to_thread(run_tool, name)
            except Exception:
                LOG.exception("도구 실행 실패: %s", name)
                return "서버 정보를 읽지 못했습니다. SSH에서 로그를 확인해 주세요."

    async def reply_command(self, interaction: discord.Interaction, name: str):
        if not self.settings.allows(interaction.user.id, interaction.guild_id, interaction.channel_id):
            await interaction.response.send_message("이 봇을 사용할 권한이 없거나 전용 채널이 아닙니다.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await self.run_readonly(name)
        await interaction.followup.send(result, ephemeral=True)

    async def link_ledger(self, interaction: discord.Interaction, code: str):
        ledger = self.ledger
        if (
            ledger is None
            or interaction.guild_id != self.settings.guild_id
            or interaction.channel_id != ledger.config.channel_id
        ):
            await interaction.response.send_message(
                "가계부 전용 채널에서만 사용할 수 있습니다.", ephemeral=True
            )
            return
        try:
            await ledger.create_webhook_link(interaction, code)
        except Exception:
            LOG.exception("/가계부연동 처리 실패")
            message = "연동 중 오류가 발생했습니다. 로그를 확인해 주세요."
            if interaction.response.is_done():
                await interaction.followup.send(message, ephemeral=True)
            else:
                await interaction.response.send_message(message, ephemeral=True)

    async def on_message(self, message: discord.Message):
        if message.guild is None:
            return
        # 다른 봇(자기 자신 포함)은 무시하되, 웹훅 메시지는 가계부 채널에서 허용
        if message.author.bot and not message.webhook_id:
            return
        # 가계부 전용 채널: 연동된 가족 누구나 사용 (서버 상태 도구와 분리)
        ledger = self.ledger
        if (
            ledger
            and message.guild.id == self.settings.guild_id
            and message.channel.id == ledger.config.channel_id
        ):
            try:
                await ledger.handle_message(message)
            except Exception:
                LOG.exception("가계부 메시지 처리 실패")
            return
        if message.webhook_id:  # 서버 상태 도구는 웹훅 불가
            return
        if not self.settings.allows(message.author.id, message.guild.id, message.channel.id):
            return
        now = time.monotonic()
        if now - self.last_message < 1.0 or not message.content.strip():
            return
        self.last_message = now
        name = select_tool(message.content)
        if name is None:
            await message.reply("아직 LLM은 연결되지 않았습니다.\n" + HELP, mention_author=False)
            return
        async with message.channel.typing():
            result = await self.run_readonly(name)
        await message.reply(result, mention_author=False)


def main():
    try:
        settings = load_config()
    except (OSError, ValueError):
        raise SystemExit("설정 파일 오류. 먼저 python -m homebot.configure를 실행하고 config.json 권한을 확인하세요.")
    client = HomeBot(settings)
    client.run(settings.token, log_level=logging.INFO)


if __name__ == "__main__":
    main()
