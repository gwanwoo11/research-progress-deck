import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from test_deck_workflow import TEMPLATE, replace_parts
from deck_package import A, Deck, P, q
from validate_deck import validate


class AgendaTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "record.json"
        self.names = ["개요", "연구 상세 내용", "추진 일정 및 향후 계획"]
        self.sections = [dict(name=n, first=a, last=b)
                         for n, a, b in zip(self.names, [3, 5, 9], [4, 8, 10])]
        self.agenda = dict(kind="kickoff", language="ko", slide=2, shape_ids=[50],
                           header_id=51, sections=self.sections)
        self.item = dict(id="A", source="Approved outline", requirement="목차 및 장 제목 대조",
                         status="verified", evidence_type="agenda",
                         review="The three chapters group both technical tracks under research details.")
        self.record = dict(korean_style=False, requirements=[self.item], agenda=self.agenda)

    def build(self, edits=None, hidden=(), extra=None, offscreen=None):
        edits = edits or {}
        parts = {}
        with Deck(TEMPLATE) as deck:
            for s in list(deck.slides())[1:]:
                root = deck.xml(s.part)
                if s.number in hidden:
                    root.set("show", "0")
                tree = root.find(f".//{q(P, 'spTree')}")
                tree.clear()
                def frame(sid, lines):
                    shape = ET.SubElement(tree, q(P, "sp"))
                    props = ET.SubElement(shape, q(P, "nvSpPr"))
                    ET.SubElement(props, q(P, "cNvPr"), id=str(sid), name="Label")
                    if sid == offscreen:
                        transform = ET.SubElement(ET.SubElement(shape, q(P, "spPr")), q(A, "xfrm"))
                        ET.SubElement(transform, q(A, "off"), x="50000000", y="0")
                        ET.SubElement(transform, q(A, "ext"), cx="10", cy="10")
                    body = ET.SubElement(shape, q(P, "txBody"))
                    for text in lines:
                        p = ET.SubElement(body, q(A, "p"))
                        ET.SubElement(ET.SubElement(p, q(A, "r")), q(A, "t")).text = text
                if s.number == 2:
                    frame(2, ["목차"])
                    frame(50, edits.get(2, [f"{i}.   {n}" for i, n in enumerate(self.names, 1)]))
                    if extra:
                        frame(53, [extra])
                else:
                    for i, section in enumerate(self.sections, 1):
                        a, b = section["first"], section["last"]
                        if a <= s.number <= b:
                            header = f"{i}. {section['name']}    {s.number-a+1}/{b-a+1}"
                            frame(51, edits.get(s.number, [header]))
                    frame(52, ["Project-specific slide topic"])
                parts[s.part] = ET.tostring(root)
        self.deck = replace_parts(parts)
        self.record["reviewed_sha256"] = hashlib.sha256(self.deck.getvalue()).hexdigest()

    def check(self, **kwargs):
        self.path.write_text(json.dumps(self.record), encoding="utf8")
        return validate(self.deck, requirements=self.path, **kwargs)

    def test_exact_agenda_and_every_header(self):
        self.build()
        result = self.check()
        self.assertEqual(result["problems"], [])
        self.assertEqual(result["agenda"]["checked_headers"], list(range(3, 11)))
        self.assertEqual(result["agenda"]["headings"], self.names)

    def test_generic_verified_with_random_quote_fails(self):
        self.build()
        del self.record["agenda"]
        self.item.update(evidence_type="slide", evidence=[dict(slide=5, quote="Project-specific")])
        self.assertIn("agenda", str(self.check()["problems"]))

    def test_extra_missing_reordered_and_wrong_counter(self):
        for page, labels in [(2, self.names + ["Other"]), (2, self.names[::-1]),
                             (2, self.names[:2]), (6, ["2. 연구 상세 내용 1/4"]),
                             (7, ["2. 개별 장치 조작 3/4"]), (10, []),
                             (4, ["1. 개요 2/2", "1. 개요 2/2"])]:
            with self.subTest(page=page, labels=labels):
                self.build({page: labels})
                self.assertIn(f"slide {page}", str(self.check()["problems"]))

    def test_presets_and_explicit_alternative(self):
        self.names[1] = self.sections[1]["name"] = "연구 내용"
        self.build()
        self.assertIn("source", str(self.check()["problems"]))
        self.agenda["source"] = "User requested the shorter research heading at outline review."
        self.assertEqual(self.check()["problems"], [])
        self.agenda["limit"] = 2
        self.assertIn("limit", str(self.check()["problems"]))

    def test_coverage_and_hidden_content(self):
        self.build(hidden=[2])
        self.assertIn("slide 2", str(self.check()["problems"]))
        self.build()
        self.sections[1]["first"] = 6
        self.assertIn("coverage", str(self.check()["problems"]))

    def test_revision_keeps_agenda_and_its_own_review(self):
        self.build()
        self.assertFalse(self.check()["problems"])
        prior = self.path.with_name("previous.json")
        prior.write_bytes(self.path.read_bytes())
        self.item["evidence_type"] = "slide"
        self.item["evidence"] = [dict(slide=5, quote="Project-specific")]
        self.assertIn("agenda", str(self.check(previous_requirements=prior)["problems"]))
        del self.record["agenda"]
        self.assertIn("previous agenda", str(self.check(previous_requirements=prior)["problems"]))

    def test_unapproved_outline_and_bad_shape_do_not_pass(self):
        self.build()
        self.agenda["header_id"] = 52
        self.assertIn("slide 3", str(self.check()["problems"]))
        self.record["agenda"] = ["개요 3", "연구 내용 7 (제안)"]
        self.assertIn("agenda", str(self.check()["problems"]))

    def test_unrelated_duplicate_and_english_agenda_requirement(self):
        self.build()
        extra = dict(self.item, id="B", evidence_type="slide", requirement="목차는 2개 항목으로 제한",
                     evidence=[dict(slide=5, quote="Project-specific")])
        self.record["requirements"].append(extra)
        self.assertIn("B: agenda", str(self.check()["problems"]))
        self.record.pop("agenda")
        self.record["requirements"] = [extra]
        extra["requirement"] = "Keep the agenda to three chapters"
        self.assertIn("agenda", str(self.check()["problems"]))

    def test_visible_agenda_with_no_declared_checks(self):
        self.build({2: self.names})
        self.record.pop("agenda")
        self.item.update(evidence_type="slide", requirement="Explain the topic",
                         evidence=[dict(slide=5, quote="Project-specific")])
        self.assertIn("agenda", str(self.check()["problems"]))

    def test_unlisted_label_and_off_canvas_frames(self):
        self.build({2: self.names}, extra="Appendix")
        self.assertIn("slide 2", str(self.check()["problems"]))
        for sid in (50, 51):
            self.build(offscreen=sid)
            self.assertIn("canvas", str(self.check()["problems"]))

    def test_change_needs_fresh_reason_and_malformed_ranges_are_rejected(self):
        self.build()
        self.agenda["change_source"] = "The last review asked for five chapters at most."
        self.check()
        prior = self.path.with_name("prior.json")
        prior.write_bytes(self.path.read_bytes())
        self.agenda["limit"] = 4
        self.assertIn("change_source", str(self.check(previous_requirements=prior)["problems"]))
        self.agenda["sections"] = None
        self.assertIn("agenda", str(self.check(previous_requirements=prior)["problems"]))

    def test_legacy_quotes_must_be_from_actual_agenda(self):
        self.build()
        self.item["evidence"] = [dict(slide=2, quote="1. 개요")]
        self.assertEqual(self.check()["problems"], [])
        self.item["evidence"] = [dict(slide=5, quote="Project-specific")]
        self.assertIn("agenda", str(self.check()["problems"]))
