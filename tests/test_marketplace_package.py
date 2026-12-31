import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MarketplacePackageTest(unittest.TestCase):
    def test_published_guides_do_not_reintroduce_korean_prose(self):
        skill = ROOT / "plugins/research-progress-deck/skills/research-progress-deck"
        guides = [ROOT / "README.md", ROOT / "tests/intent-replay.md", skill / "SKILL.md"]
        for guide in (skill / "references").glob("*.md"):
            if not guide.name.endswith("-profile.md"):
                guides.append(guide)
        for guide in guides:
            with self.subTest(guide=guide.name):
                self.assertNotRegex(guide.read_text(encoding="utf-8"), r"[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7ff]")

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
        self.assertRegex(manifests[0]["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(manifests[0]["version"], manifests[1]["version"])
        skill = package / "skills" / codex_entry["name"]
        self.assertEqual(list(package.rglob("SKILL.md")), [skill / "SKILL.md"])
        self.assertTrue((skill / "assets/progress_review_blank.pptx").is_file())
        for path in ("assets/requirements.example.json", "references/requirements.md",
                     "scripts/deck_visuals.py", "scripts/slide_cleanliness.py",
                     "scripts/agenda_presets.py", "scripts/deck_agenda.py", "references/agenda.md",
                     "scripts/deck_interview.py", "scripts/deck_requirements.py", "scripts/korean_style.py"):
            with self.subTest(path=path):
                self.assertTrue((skill / path).is_file())
