import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MarketplacePackageTest(unittest.TestCase):
    def test_both_marketplaces_install_the_same_version_and_skill(self):
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(codex["name"], claude["name"])
        codex_entry, = codex["plugins"]
        claude_entry, = claude["plugins"]
        self.assertEqual(codex_entry["name"], claude_entry["name"])
        package = ROOT / codex_entry["source"]["path"]
        self.assertEqual(package, ROOT / claude_entry["source"])
        manifests = [json.loads((package / path).read_text(encoding="utf-8"))
                     for path in ("plugin.json", ".claude-plugin/plugin.json")]
        for manifest in manifests:
            self.assertEqual(manifest["name"], codex_entry["name"])
        self.assertTrue(manifests[0]["version"])
        self.assertEqual(manifests[0]["version"], manifests[1]["version"])
        skill = package / "skills" / codex_entry["name"]
        self.assertEqual(list(package.rglob("SKILL.md")), [skill / "SKILL.md"])
        self.assertTrue((skill / "assets/progress_review_blank.pptx").is_file())
