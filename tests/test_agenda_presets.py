import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/research-progress-deck/skills/research-progress-deck/scripts"
sys.path.insert(0, str(SCRIPTS))
from agenda_presets import default_headings


class AgendaPresetsTest(unittest.TestCase):
    def test_korean_agendas(self):
        expected = {
            "kickoff": ["개요", "연구 상세 내용", "추진 일정 및 향후 계획"],
            "research_plan": ["연구 배경 및 목적", "연구 내용 및 방법", "연구 추진계획"],
            "interim": ["연구 개요", "연구 수행 내용", "주요 연구 결과", "향후 계획"],
            "final": ["연구 개요", "연구 수행 내용", "연구 결과", "결론 및 활용 방안"],
            "academic": ["서론", "연구 방법", "연구 결과", "고찰", "결론"],
            "progress": ["연구 개요", "연구 진행 현황", "주요 결과", "향후 계획"],
            "literature": ["조사 배경 및 목적", "조사 내용", "비교 및 분석", "결론"],
        }
        for kind, headings in expected.items():
            with self.subTest(kind=kind):
                self.assertEqual(default_headings(kind, "ko"), headings)

    def test_english_agendas(self):
        expected = {
            "kickoff": ["Overview", "Research Details", "Timeline and Next Steps"],
            "research_plan": ["Background and Objectives", "Research Scope and Methods", "Implementation Plan"],
            "interim": ["Research Overview", "Work Completed", "Key Findings", "Next Steps"],
            "final": ["Research Overview", "Work Completed", "Results", "Conclusions and Applications"],
            "academic": ["Introduction", "Methods", "Results", "Discussion", "Conclusion"],
            "progress": ["Research Overview", "Progress to Date", "Key Results", "Next Steps"],
            "literature": ["Background and Objectives", "Literature Review", "Comparison and Analysis", "Conclusion"],
        }
        for kind, headings in expected.items():
            with self.subTest(kind=kind):
                self.assertEqual(default_headings(kind, "en"), headings)

    def test_customizing_one_agenda_preserves_defaults(self):
        headings = default_headings("progress", "en")
        headings[0] = "Project-specific slide topic"
        self.assertEqual(default_headings("progress", "en")[0], "Research Overview")

    def test_unknown_kind_or_language_raises_value_error(self):
        for kind, language in [("other", "ko"), ("progress", "fr"), ("kickoff", "EN")]:
            with self.subTest(kind=kind, language=language), self.assertRaises(ValueError):
                default_headings(kind, language)

    def test_kickoff_cli_emits_utf8_json(self):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPTS / "agenda_presets.py", "kickoff", "ko"],
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), ["개요", "연구 상세 내용", "추진 일정 및 향후 계획"])
