import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from plugins.dsh_persona.plugin import create_plugin


class Commands(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.plugin = create_plugin()
        self.api = AsyncMock()
        self.api.list.return_value = {"profiles": [{"name": "DS娘"}, {"name": "麦麦"}]}
        self.api.get_current.return_value = {"name": "DS娘"}
        self.api.switch.return_value = {"current": {"name": "麦麦"}}
        self.plugin._set_context(SimpleNamespace(personality=self.api, send=AsyncMock()))

    async def test_list(self):
        await self.plugin.query("stream", {"query": "人设列表"})
        self.plugin.ctx.send.text.assert_awaited_once_with("当前人设为 DS娘\n可选人设有 DS娘、麦麦", "stream")

    async def test_no_change(self):
        for name in ("不存在", "DS娘"):
            await self.plugin.select({"target": name})
        self.api.switch.assert_not_awaited()

    async def test_race_and_random(self):
        await asyncio.gather(*(self.plugin.change("stream", {"random": "随机人设"}) for _ in range(2)))
        self.api.switch.assert_awaited_once_with("麦麦")
