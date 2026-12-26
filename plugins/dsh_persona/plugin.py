"""Use the host's operator and per-command access controls."""
import asyncio
import random
import time

from maibot_sdk import Command, MaiBotPlugin


class PersonaPlugin(MaiBotPlugin):
    def __init__(self):
        super().__init__()
        self.lock = asyncio.Lock()
        self.ready_at = 0.0

    async def on_load(self):
        self.ctx.logger.info("DSH 人设指令已加载")

    async def on_unload(self):
        self.ready_at = 0.0

    async def on_config_update(self, scope, config_data, version):
        # Profiles are read from the host on every request.
        pass

    async def names(self):
        data = await self.ctx.personality.list()
        return [item["name"] for item in data["profiles"]]

    async def respond(self, stream, message):
        await self.ctx.send.text(message, stream)
        return True, "人设指令已处理", 1

    @Command("profiles", description="查看人设库", pattern=r"^/(?P<query>人设列表|当前人设)$")
    async def query(self, stream_id, matched_groups, **kwargs):
        current = await self.ctx.personality.get_current()
        msg = "当前人设为 " + (current["name"] or "自定义")
        if matched_groups["query"] == "人设列表":
            msg += "\n可选人设有 " + "、".join(await self.names())
        return await self.respond(stream_id, msg)

    @Command("change", description="切换全局人设", permission="operator",
             pattern=r"^/(?:(?P<random>随机人设)|切换人设\s+(?P<target>[^\r\n]+))$")
    async def change(self, stream_id, matched_groups, **kwargs):
        async with self.lock:
            msg = await self.select(matched_groups)
        return await self.respond(stream_id, msg)

    async def select(self, groups):
        names = await self.names()
        active = (await self.ctx.personality.get_current())["name"]
        target = (groups.get("target") or "").strip()
        if groups.get("random"):
            options = [n for n in names if n != active]
            if not options:
                return "没有其他可切换的人设"
            target = random.choice(options)
        if target not in names:
            return "没找到这个人设，发送 /人设列表 查看"
        if target == active:
            return "已经是 " + active
        if time.monotonic() < self.ready_at:
            return "切换太快了，请稍后再试"
        result = await self.ctx.personality.switch(target)
        self.ready_at = time.monotonic() + 30
        return "所有会话的人设已切换为 " + result["current"]["name"]


def create_plugin():
    return PersonaPlugin()
