import json
import hashlib
import tempfile
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins/research-progress-deck/skills/research-progress-deck"
TEMPLATE = ROOT / "assets" / "progress_review_blank.pptx"
sys.path.insert(0, str(ROOT / "scripts"))

from deck_package import Deck
from science_handoff import read_evidence_map, deck_claims


def claim(status, uses):
    return {"statement": "Supported observation", "status": status, "uses": uses,
            "evidence": [{"source": "S1", "locator": "Table 1, row B"}],
            "changed_sources": ["S1"] if status == "changed" else [],
            "changed_targets": [], "definition_changed": False, "issues": []}


class ScientificHandoffTest(unittest.TestCase):
    def test_reports_target_slide_and_keeps_unlinked_claims_separate(self):
        with Deck(TEMPLATE) as deck:
            slide = list(deck.slides())[7]
        project = ROOT / "project.json"
        report = {
            "question": "What changed?",
            "decisions": [],
            "sources": {"S1": "readings.csv"},
            "claims": {
                "C1": claim("changed", [{"path": "assets/progress_review_blank.pptx",
                                         "locator": f"slide-id:{slide.id} | publication table"}]),
                "C2": claim("current", [{"path": "assets/progress_review_blank.pptx",
                                         "locator": "slide-id:999999 | an absent slide"}]),
                "C3": claim("changed", [{"path": "draft.md", "locator": "Conclusion"}]),
            },
        }
        result = deck_claims(project, TEMPLATE, report)
        first, missing = result["linked_claims"]
        self.assertEqual(first["slides"][0]["slide_number"], 8)
        self.assertEqual(first["evidence"][0]["path"], "readings.csv")
        self.assertTrue(first["needs_review"])
        self.assertIsNone(missing["slides"][0]["slide_number"])
        self.assertTrue(missing["needs_review"])
        self.assertEqual([item["id"] for item in result["unlinked_claims"]], ["C3"])

    def test_new_deck_filename_uses_registered_older_path(self):
        with Deck(TEMPLATE) as deck:
            slide_id = list(deck.slides())[7].id
        report = {"question": "Question", "decisions": [], "sources": {"S1": "readings.csv"},
                  "claims": {"C1": claim("current", [{"path": "earlier.pptx",
                                                       "locator": f"slide-id:{slide_id} | results"}])}}
        result = deck_claims(ROOT / "project.json", TEMPLATE, report, ROOT / "earlier.pptx")
        self.assertEqual(result["linked_claims"][0]["slides"][0]["slide_number"], 8)
        self.assertTrue(result["deck_version_changed"])
        self.assertTrue(result["linked_claims"][0]["needs_review"])

    def test_read_map_checks_changed_missing_and_unverified_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            project = base / "map.json"
            source = base / "reading.csv"
            source.write_bytes(b"original")
            sha = hashlib.sha256(source.read_bytes()).hexdigest()
            data = {
                "version": 1,
                "sources": {"S": {"path": source.name, "sha256": sha}, "U": source.name},
                "claims": {sid: {"statement": "Observation", "evidence": [{"source": sid}]} for sid in ("S", "U")},
            }
            project.write_text(json.dumps(data), encoding="utf-8")
            result = read_evidence_map(project)["claims"]
            self.assertEqual(result["S"]["status"], "current")
            self.assertEqual(result["U"]["status"], "unverified")
            source.write_bytes(b"revised")
            self.assertEqual(read_evidence_map(project)["claims"]["S"]["changed_sources"], ["S"])
            source.unlink()
            self.assertIn("S: source file missing", read_evidence_map(project)["claims"]["S"]["issues"])
