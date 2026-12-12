"""The manifests repeat values of each other; scripts/package.py must catch any drift."""

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package", ROOT / "scripts" / "package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)

COPIED = ["plugin.json", "mcp.json", ".mcp.json", ".claude-plugin", "CHANGELOG.md", "skills/briefsenden"]


class PackageCheckTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        for entry in COPIED:
            source, target = ROOT / entry, self.root / entry
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target) if source.is_dir() else shutil.copy(source, target)
        self.addCleanup(setattr, package, "ROOT", package.ROOT)
        package.ROOT = self.root

    def replace(self, path: str, old: str, new: str) -> None:
        file = self.root / path
        text = file.read_text(encoding="utf-8")
        self.assertIn(old, text)
        file.write_text(text.replace(old, new), encoding="utf-8")

    def test_repository_manifests_agree(self):
        self.assertRegex(package.check(), r"^\d+\.\d+\.\d+$")

    def test_drift_between_manifests_is_rejected(self):
        cases = [
            (".claude-plugin/plugin.json", "/en/api-docs/mcp", "/en/api-docs"),
            (".claude-plugin/plugin.json", '"einschreiben"', '"fax"'),
            (".claude-plugin/plugin.json", "/datenschutz", "/privacy"),
            (".claude-plugin/marketplace.json", '"name": "briefsenden",\n      "source"', '"name": "letters",\n      "source"'),
            (".mcp.json", "https://www.briefsenden.com/mcp", "https://example.com/mcp"),
            ("skills/briefsenden/agents/openai.yaml", 'value: "briefsenden"', 'value: "letters"'),
            ("skills/briefsenden/agents/openai.yaml", "https://www.briefsenden.com/mcp", "https://example.com/mcp"),
        ]
        for path, old, new in cases:
            with self.subTest(path=path, new=new):
                self.setUp()
                self.replace(path, old, new)
                with self.assertRaises(SystemExit):
                    package.check()


if __name__ == "__main__":
    unittest.main()
