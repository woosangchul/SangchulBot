import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from homebot.config import Config, load_config
from homebot.router import select_tool, run_tool
from homebot import tools


class TestBot(unittest.TestCase):
    def test_allowlist(self):
        cfg = Config("fake-token", 1, 2, 3)
        self.assertTrue(cfg.allows(1, 2, 3))
        for ids in [(4, 2, 3), (1, 4, 3), (1, 2, 4), (1, None, 3)]:
            self.assertFalse(cfg.allows(*ids))

    def test_config_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(dict(token="fake", owner_id=1, guild_id=2, channel_id=3)))
            path.chmod(0o644)
            with self.assertRaises(ValueError):
                load_config(path)
            path.chmod(0o600)
            self.assertTrue(load_config(path).allows(1, 2, 3))

    def test_routing(self):
        for message in ["지금 서버 상태 알려줘", "메모리 확인", "CPU 사용량"]:
            self.assertEqual(select_tool(message), "status")
        self.assertEqual(select_tool("지금 온도 몇 도야?"), "temperature")
        self.assertEqual(select_tool("ping"), "ping")
        self.assertIsNone(select_tool("뉴스 수집"))
        self.assertIsNone(select_tool("rm -rf /"))
        with self.assertRaises(ValueError):
            run_tool("shell")

    def test_temperature(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "temp"
            path.write_text("48250\n")
            with patch.object(tools, "THERMAL", path):
                self.assertEqual(tools.get_temperature(), "🌡️ CPU 온도: 48.2°C")
            with patch.object(tools, "THERMAL", path.with_name("missing")):
                self.assertIn("읽을 수 없습니다", tools.get_temperature())

    def test_status_real_linux(self):
        result = tools.get_server_status()
        for label in ("CPU 사용량", "RAM", "루트 디스크", "가동 시간"):
            self.assertIn(label, result)


if __name__ == "__main__":
    unittest.main()
