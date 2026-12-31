import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from test_deck_workflow import TEMPLATE, replace_parts
from deck_inventory import inventory, reading_view
from deck_package import A, P, Deck, q
from validate_deck import validate


def wrapped_deck(title="표본을 분류한다 [1]", cell="일치율이 높음", fallback="대체 문장이다"):
    with Deck(TEMPLATE) as deck:
        part = list(deck.slides())[6].part
        root = deck.xml(part)
        tree = root.find(f".//{q(P, 'spTree')}")
        tree[2:] = [ET.fromstring(f"""
            <mc:AlternateContent xmlns:p="{P}" xmlns:a="{A}"
                xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">
              <mc:Choice Requires="a">
                <p:grpSp>
                  <mc:AlternateContent>
                    <mc:Choice Requires="a">
                      <p:sp><p:txBody><a:p><a:r><a:t>{title}</a:t></a:r></a:p></p:txBody></p:sp>
                    </mc:Choice>
                    <mc:Choice Requires="p">
                      <p:sp><p:txBody><a:p><a:r><a:t>둘째 선택이다</a:t></a:r></a:p></p:txBody></p:sp>
                    </mc:Choice>
                  </mc:AlternateContent>
                  <mc:AlternateContent>
                    <mc:Fallback>
                      <p:graphicFrame><a:graphic><a:graphicData>
                        <a:tbl><a:tr><a:tc><a:txBody><a:p>
                          <mc:AlternateContent>
                            <mc:Choice Requires="a"><a:r><a:t>{cell}</a:t></a:r></mc:Choice>
                            <mc:Fallback><a:r><a:t>대체 셀이다</a:t></a:r></mc:Fallback>
                          </mc:AlternateContent>
                        </a:p></a:txBody></a:tc></a:tr></a:tbl>
                      </a:graphicData></a:graphic></p:graphicFrame>
                    </mc:Fallback>
                  </mc:AlternateContent>
                  <p:grpSp>
                    <p:nvGrpSpPr><p:cNvPr hidden="1"/></p:nvGrpSpPr>
                    <p:sp><p:txBody><a:p><a:r><a:t>숨긴 문장이다</a:t></a:r></a:p></p:txBody></p:sp>
                  </p:grpSp>
                </p:grpSp>
              </mc:Choice>
              <mc:Fallback>
                <p:sp><p:txBody><a:p><a:r><a:t>{fallback}</a:t></a:r></a:p></p:txBody></p:sp>
              </mc:Fallback>
            </mc:AlternateContent>""")]
        return replace_parts({part: ET.tostring(root)}, hide_agenda=True)


class AlternateContentTest(unittest.TestCase):
    def test_inventory_and_reading_view_select_one_branch(self):
        with Deck(wrapped_deck()) as deck:
            shapes = inventory(deck, include_text=True)["slides"][6]["shapes"]
            self.assertEqual([shape["kind"] for shape in shapes], ["group"])
            text, table, hidden = shapes[0]["children"]
            self.assertEqual(text["paragraphs"], ["표본을 분류한다 [1]"])
            self.assertEqual(table["cells"], [["일치율이 높음"]])
            self.assertEqual(hidden["children"][0]["paragraphs"], ["숨긴 문장이다"])
            frames = reading_view(deck)["slides"][6]["text_frames"]
            self.assertEqual([frame["paragraphs"] for frame in frames],
                             [[{"text": "표본을 분류한다 [1]", "level": 0}]])

    def test_only_visible_text_counts_for_requirements_and_style(self):
        deck = wrapped_deck()
        item = dict(id="R01", source="user", status="verified", requirement="Compare groups",
                    review="Checked table and title.", evidence=[dict(slide=7, quote="일치율")],
                    exclude=["분류한다", "숨긴 문장", "대체", "둘째 선택"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            path.write_text(json.dumps(dict(korean_style=True, requirements=[item],
                                            reviewed_sha256=hashlib.sha256(deck.getvalue()).hexdigest())),
                            encoding="utf-8")
            problems = validate(deck, requirements=path)["problems"]
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(any("contains excluded text" in p and "분류한다" in p for p in problems))
        self.assertTrue(any("Korean sentence ending: 표본을 분류한다 [1]" in p for p in problems))
        self.assertTrue(any("Korean predicate nominalization: 일치율이 높음" in p for p in problems))

    def test_original_scope_uses_selected_text_and_table_cells(self):
        original = wrapped_deck()
        for change in (dict(title="수정된 제목"), dict(cell="수정된 표")):
            with self.subTest(change=change):
                problems = validate(wrapped_deck(**change), original=original, strict_assets=True)["problems"]
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("original slide 7", problems[0])
                self.assertIn("changed outside the requested scope", problems[0])
        self.assertEqual(validate(wrapped_deck(fallback="대체 제목"), original=original,
                                  strict_assets=True)["problems"], [])
