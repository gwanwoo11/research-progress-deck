import hashlib
import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unicodedata import normalize
from xml.etree import ElementTree as ET

from test_deck_workflow import ROOT, TEMPLATE, replace_parts

sys.path.insert(0, str(ROOT / "scripts"))
from deck_package import A, P, Deck, q
from validate_deck import validate


class ReviewTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.record = Path(directory.name) / "talk.requirements.json"
        with Deck(TEMPLATE) as deck:
            slide = list(deck.slides())[6]
            root = deck.xml(slide.part)
            table = root.find(f".//{q(A, 'tbl')}")
            table.find(f".//{q(A, 't')}").text = "표본을 분류한다."
            hidden = ET.SubElement(root.find(f".//{q(P, 'spTree')}"), q(P, "grpSp"))
            props = ET.SubElement(hidden, q(P, "nvGrpSpPr"))
            ET.SubElement(props, q(P, "cNvPr"), hidden="1")
            hidden.append(deepcopy(next(root.iter(q(P, "sp")))))
            next(hidden.iter(q(A, "t"))).text = "숨긴 근거가 있다."
            note = deck.xml(slide.notes)
            next(note.iter(q(A, "t"))).text = "노트에만 있다."
            self.deck = replace_parts({slide.part: ET.tostring(root), slide.notes: ET.tostring(note)}, hide_agenda=True)
        self.item = dict(id="R01", source="user", requirement="Compare examples",
                         review="The table quotes the source sentence.", status="verified",
                         evidence=[dict(slide=7, quote="표본을 분류한다.")])
        self.data = dict(korean_style=True, reviewed_sha256=hashlib.sha256(self.deck.getvalue()).hexdigest(),
                         requirements=[self.item],
                         verbatim=[dict(slide=7, text="표본을 분류한다.", source="Quoted input")])

    def check(self, **kwargs):
        self.record.write_text(json.dumps(self.data), encoding="utf-8")
        return validate(self.deck, requirements=self.record, **kwargs)

    def save_previous(self):
        previous = self.record.with_name("previous.json")
        previous.write_text(json.dumps(self.data), encoding="utf-8")
        return previous

    def test_unfinished_interview_prevents_verified_delivery(self):
        self.data["brief"] = {"topic": "Catalogue accuracy", "rounds": []}
        result = self.check()
        self.assertTrue(any("audience" in p for p in result["problems"]))
        self.data["brief"].update(audience="New staff", purpose="Teach matching",
                                  focus="Missing IDs", scope="One batch",
                                  story="Walk through one specimen", evidence="Register",
                                  outline_approved=False)
        self.assertTrue(self.check()["problems"])
        self.data["brief"]["outline_approved"] = True
        result = self.check()
        self.assertTrue(any("slide 7: visual review required" in p for p in result["problems"]))
        self.data["visual_review"] = [
            dict(slides=[4, 5, 6], reason="The source template requires wide comparison panels below the text."),
            dict(slides=[7, 8, 9], reason="Readers compare the same criteria across each pair of columns."),
        ]
        self.assertEqual(self.check()["problems"], [])
        previous = self.save_previous()
        del self.data["brief"]
        self.assertIn("brief", self.check(previous_requirements=previous)["problems"][0])

    def test_revision_requires_previous_or_explicit_first_record(self):
        self.assertNotIn("previous_requirements", validate(self.deck, original=self.deck))
        self.assertEqual(self.check()["previous_requirements"], "not checked")
        with self.assertRaisesRegex(ValueError, "--previous-requirements"):
            self.check(original=self.deck)
        first = self.check(original=self.deck, first_record=True)
        self.assertEqual(first["previous_requirements"], "not checked")
        self.assertEqual(first["problems"], [])
        previous = self.save_previous()
        report = self.check(original=self.deck, previous_requirements=previous)
        self.assertEqual(report["previous_requirements"], "checked")
        self.assertEqual(report["problems"], [])
        with self.assertRaisesRegex(ValueError, "--first-record"):
            self.check(original=self.deck, previous_requirements=previous, first_record=True)
        with self.assertRaisesRegex(ValueError, "--first-record"):
            validate(self.deck, original=self.deck, first_record=True)

    def test_visible_table_quote_and_scoped_style(self):
        result = self.check()
        self.assertEqual(result["matched_requirements"], ["R01"])
        self.assertEqual([x["text"] for x in result["verbatim_matches"]], ["표본을 분류한다."])
        self.assertEqual(result["problems"], [])
        self.data["verbatim"][0]["slide"] = 4
        issues = self.check()["problems"]
        self.assertEqual(len(issues), 1)
        self.assertIn("slide 7", issues[0])
        self.assertIn("표본을 분류한다.", issues[0])
        self.assertEqual(validate(self.deck, original=self.deck, changed=[3], korean_style=True)["style_slides"], [3])

    def test_same_words_in_flat_list_do_not_meet_hierarchy_requirement(self):
        self.item["evidence"] = [dict(slide=3, quote="원본 번호 대조", parent="표본 분류")]
        self.data.pop("verbatim")
        with Deck(TEMPLATE) as deck:
            slide = list(deck.slides())[2]
            root = deck.xml(slide.part)
            tree = root.find(f".//{q(P, 'spTree')}")
            body = ET.SubElement(ET.SubElement(tree, q(P, "sp")), q(P, "txBody"))
            for level, text in [(0, "표본 분류"), (1, "원본 번호 대조")]:
                p = ET.SubElement(body, q(A, "p"))
                style = ET.SubElement(p, q(A, "pPr"), lvl=str(level))
                ET.SubElement(ET.SubElement(p, q(A, "r")), q(A, "t")).text = text
            for level in ("1", "0"):
                style.set("lvl", level)
                self.deck = replace_parts({slide.part: ET.tostring(root)}, hide_agenda=True)
                self.data["reviewed_sha256"] = hashlib.sha256(self.deck.getvalue()).hexdigest()
                problems = self.check()["problems"]
                if level == "1":
                    self.assertEqual(problems, [])
                else:
                    self.assertIn("one level below", problems[0])

    def test_revision_preserves_checks_and_reports_removed_constraints(self):
        self.item.update(exclude=["Omit this", "Another phrase"],
                         evidence=[dict(slide=2, quote="표본을 분류한다.", parent="First group")])
        previous = self.save_previous()
        self.item.update(exclude=["Another phrase"], evidence=[dict(slide=7, quote="표본을 분류한다.")])
        self.data["korean_style"] = False
        result = self.check(previous_requirements=previous)
        for expected in ("Omit this", "korean_style", "First group"):
            self.assertTrue(any(expected in p for p in result["problems"]), result)
        self.assertEqual(result["matched_requirements"], [])

    def test_retirement_requires_reason_and_change_source(self):
        self.item["exclude"] = ["Old exclusion"]
        previous = self.save_previous()
        self.data["requirements"].append(dict(self.item, id="R02", requirement="Use the revised scope"))
        self.item.update(status="retired", review="-", exclude=[])
        invalid = self.check(previous_requirements=previous)
        for expected in ("review", "change_source"):
            self.assertTrue(any(expected in p for p in invalid["problems"]), invalid)
        self.item.update(review="User replaced the table comparison with R02.", change_source="TBD")
        self.assertTrue(self.check(previous_requirements=previous)["problems"])
        self.item["change_source"] = "User correction on 30 December"
        retired = self.check(previous_requirements=previous)
        self.assertEqual(retired["problems"], [])
        self.assertEqual(retired["newly_retired_requirements"], ["R01"])
        self.assertEqual(retired["matched_requirements"], ["R02"])
        self.assertEqual(self.check(previous_requirements=self.save_previous())["newly_retired_requirements"], [])

    def test_off_slide_requires_verified_review_without_slide_anchors(self):
        self.item.update(evidence_type="off_slide", requirement="Deliver the deck separately.",
                         review="Opened the delivered PPTX and checked its filename.")
        mixed = self.check()
        self.assertTrue(any("off_slide" in p for p in mixed["problems"]))
        self.assertEqual(mixed["matched_requirements"], [])
        self.item.pop("evidence")
        self.item["exclude"] = ["Unrelated phrase"]
        self.assertTrue(self.check()["problems"])
        self.item.pop("exclude")
        report = self.check()
        self.assertEqual(report["problems"], [])
        self.assertEqual(report["matched_requirements"], [])
        self.assertEqual(report["off_slide_requirements"], ["R01"])
        for status, review in (("pending", self.item["review"]), ("verified", "Pending."),
                               ("verified", "검토 예정"), ("verified", "-"), ("verified", "")):
            with self.subTest(status=status, review=review):
                self.item.update(status=status, review=review)
                failed = self.check()
                self.assertTrue(failed["problems"])
                self.assertEqual(failed["off_slide_requirements"], [])

    def test_slide_evidence_cannot_be_bypassed_by_changing_type(self):
        previous = self.save_previous()
        self.item.update(evidence_type="off_slide", evidence=[])
        self.assertTrue(self.check(previous_requirements=previous)["problems"])
        self.item.update(evidence_type="typo")
        with self.assertRaisesRegex(ValueError, "evidence_type"):
            self.check()

    def test_pending_review_cannot_be_marked_verified(self):
        for review in ("pending", "Pending: inspect final render", "최종 검토 대기", "TBD.", "placeholder"):
            with self.subTest(review=review):
                self.item["review"] = review
                result = self.check()
                self.assertTrue(result["problems"])
                self.assertEqual(result["matched_requirements"], [])

    def test_normalization_preserves_hierarchy_and_exclusions_when_slides_move(self):
        self.item.update(evidence=[dict(slide=2, parent="표본 분류", quote="원본 대조")],
                         exclude=["착수회의 협의 사항"])
        previous = self.save_previous()
        self.item.update(evidence=[dict(slide=3, parent=normalize("NFD", "표본  분류"), quote="원본 대조")],
                         exclude=[normalize("NFD", "착수회의\n협의 사항")])
        with Deck(TEMPLATE) as deck:
            slide = list(deck.slides())[2]
            root = deck.xml(slide.part)
            tree = root.find(f".//{q(P, 'spTree')}")
            body = ET.SubElement(ET.SubElement(tree, q(P, "sp")), q(P, "txBody"))
            for level, text in [(0, "표본\u00a0분류"), (1, normalize("NFD", "원본\n대조"))]:
                p = ET.SubElement(body, q(A, "p"))
                ET.SubElement(p, q(A, "pPr"), lvl=str(level))
                ET.SubElement(ET.SubElement(p, q(A, "r")), q(A, "t")).text = text
            self.deck = replace_parts({slide.part: ET.tostring(root)}, hide_agenda=True)
        self.data["reviewed_sha256"] = hashlib.sha256(self.deck.getvalue()).hexdigest()
        self.assertEqual(self.check(previous_requirements=previous)["problems"], [])
        self.item["exclude"].append("원본\u00a0 대조")
        issues = self.check(previous_requirements=previous)["problems"]
        self.assertEqual(len(issues), 1)
        self.assertIn("slide 3 contains excluded text", issues[0])

    def test_hidden_and_note_text_cannot_supply_evidence(self):
        self.item["evidence"] = [dict(slide=7, quote=quote) for quote in ("숨긴 근거", "노트에만")]
        problems = self.check()["problems"]
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("lacks visible text" in p for p in problems))

    def test_pending_stale_forbidden_and_wrong_page_fail(self):
        self.data["reviewed_sha256"] = "old"
        self.item.update(status="pending", review="", exclude=["표본을 분류"],
                         evidence=[dict(slide=8, quote="표본을 분류한다.")])
        errors = self.check()["problems"]
        for expected in ("different PPTX", "missing review", "not been verified", "excluded text", "slide 8"):
            self.assertTrue(any(expected in p for p in errors), errors)

    def test_duplicate_empty_unverified_and_removed_requirements(self):
        self.data["requirements"].append(self.item)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check()
        self.data["requirements"] = []
        with self.assertRaisesRegex(ValueError, "nonempty"):
            self.check()
        self.data["requirements"] = [self.item]
        previous = self.save_previous()
        self.item["id"] = "R02"
        self.assertIn("R01", self.check(previous_requirements=previous)["problems"][0])
        self.item["id"] = "R01"
        self.item["requirement"] = "A different constraint"
        self.assertIn("R01", self.check(previous_requirements=previous)["problems"][0])
        self.item.update(status="retired", review="Withdrawn")
        self.assertTrue(self.check()["problems"])
