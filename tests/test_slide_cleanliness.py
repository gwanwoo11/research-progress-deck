import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from test_deck_workflow import TEMPLATE, replace_parts
from deck_package import A, Deck, P, q
from validate_deck import validate


def extra_box(text, *, y=6100000, run="", body="", fill="", group=False, hide_agenda=False):
    with Deck(TEMPLATE) as deck:
        slide = list(deck.slides())[2]
        root = deck.xml(slide.part)
        tree = root.find(f".//{q(P, 'spTree')}")
        box = ET.fromstring(f"""
            <p:sp xmlns:p="{P}" xmlns:a="{A}">
              <p:nvSpPr><p:cNvPr name="Comment" id="901"/><p:cNvSpPr txBox="1"/></p:nvSpPr>
              <p:spPr><a:xfrm><a:off x="900000" y="{y}"/>
                <a:ext cx="9000000" cy="370000"/></a:xfrm>{fill}</p:spPr>
              <p:txBody><a:bodyPr>{body}</a:bodyPr>
                <a:p><a:r><a:rPr {run if not run.startswith('<') else ''}>
                  {run if run.startswith('<') else ''}</a:rPr><a:t>{text}</a:t></a:r></a:p>
              </p:txBody>
            </p:sp>""")
        if group:
            tree = ET.SubElement(tree, q(P, "grpSp"))
        tree.append(box)
        return replace_parts({slide.part: ET.tostring(root)}, hide_agenda=hide_agenda)


class CleanSlideTest(unittest.TestCase):
    def test_unrequested_summary_and_straw_man(self):
        for text, flag in (("한 줄 요약: 적용 범위 정리", "recap"),
                           ("핵심 시사점", "recap"),
                           ("결과의 증가를 뜻하지만 성능 향상으로 해석하는 것은 아님", "disclaimer"),
                           ("단순한 대체가 아니라 판단 지원", "disclaimer"),
                           ("효과를 의미하지는 않음", "disclaimer"),
                           ("이를 개선으로 해석할 수 없음", "disclaimer"),
                           ("This does not mean the model is safe", "disclaimer")):
            with self.subTest(text=text):
                problems = validate(extra_box(text), TEMPLATE, [3])["problems"]
                self.assertTrue(any(flag in p and "slide 3" in p and "901" in p for p in problems), problems)

    def test_added_side_note_without_trigger_words(self):
        problems = validate(extra_box("추가 설명을 위한 참고 사항", group=True), TEMPLATE, [3])["problems"]
        self.assertTrue(any("unapproved text box" in p for p in problems), problems)

    def test_recap_in_body_is_blocked_without_an_extra_shape(self):
        with Deck(TEMPLATE) as deck:
            part = "ppt/slides/slide3.xml"
            root = deck.xml(part)
            root.find(f".//{q(P, 'txBody')}//{q(A, 't')}").text = "한 줄 요약"
            result = validate(replace_parts({part: ET.tostring(root)}), TEMPLATE, [3])
        self.assertTrue(any("unrequested recap" in p for p in result["problems"]))

    def test_physical_checks_are_independent_of_wording(self):
        white = '<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>'
        for run, body, flag in [(white, "", "contrast"),
                                ('<a:solidFill><a:schemeClr val="bg1"/></a:solidFill>', "", "contrast"),
                                ('sz="700"', "", "tiny"),
                                ('spc="-180"', "", "spacing"),
                                ('sz="1800"', '<a:normAutofit fontScale="50000"/>', "shrink"),
                                ('<a:noFill/>', "", "invisible")]:
            with self.subTest(flag=flag):
                problems = validate(extra_box("검토 결과", run=run, body=body))["problems"]
                self.assertTrue(any(flag in p for p in problems), problems)
        dark = '<a:solidFill><a:srgbClr val="123456"/></a:solidFill>'
        errors = validate(extra_box("검토 결과", run=white, fill=dark))["problems"]
        self.assertFalse(any("contrast" in p for p in errors))

    def test_explicit_request_is_exact_and_does_not_bypass_legibility(self):
        text = "핵심 요약"
        item = dict(id="R1", requirement="Include the requested summary", status="verified",
                    review="Checked the exact requested label", source="User asked for a summary on slide 3",
                    evidence=[dict(slide=3, quote=text)])
        approval = dict(slide=3, shape_id="901", text=text, requirement_id="R1")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "talk.json"
            for size, shape, expected in [(1600, "901", None), (1600, "900", "recap"), (500, "901", "tiny")]:
                deck = extra_box(text, run=f'sz="{size}"', hide_agenda=True)
                path.write_text(json.dumps(dict(korean_style=True, requirements=[item],
                                    reviewed_sha256=hashlib.sha256(deck.getvalue()).hexdigest(),
                                    requested_text=[dict(approval, shape_id=shape)])), encoding="utf8")
                problems = validate(deck, requirements=path)["problems"]
                if expected:
                    self.assertTrue(any(expected in p for p in problems), problems)
                else:
                    self.assertEqual(problems, [])
