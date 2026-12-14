"""server.json is the entry in the official MCP Registry; it must name this repo and the server the plugin connects to.

The match with the live server card on briefsenden.com is checked by .github/workflows/mcp-registry.yml before publishing.
"""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ServerJsonTest(unittest.TestCase):
    def setUp(self):
        self.server = load("server.json")

    def test_uses_the_registry_schema_and_namespace(self):
        self.assertEqual(self.server["$schema"], "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json")
        self.assertEqual(self.server["name"], "com.briefsenden/mcp")
        self.assertLessEqual(len(self.server["description"]), 100)

    def test_names_this_repository(self):
        self.assertEqual(self.server["repository"]["url"], load("plugin.json")["repository"])
        self.assertEqual(self.server["repository"]["source"], "github")

    def test_remote_is_the_server_of_the_plugin(self):
        urls = {server["url"] for server in load("mcp.json")["mcpServers"].values()}
        self.assertEqual({remote["url"] for remote in self.server["remotes"]}, urls)


if __name__ == "__main__":
    unittest.main()
