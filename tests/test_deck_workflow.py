import io
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "plugins/research-progress-deck/skills/research-progress-deck"
sys.path.insert(0, str(ROOT / "scripts"))

from deck_inventory import inventory, reading_view
from deck_package import A, Deck, P, R, paragraph_text, q
from edit_deck import edit
from term_scan import pptx_texts
from validate_deck import template_tokens, validate

TEMPLATE = ROOT / "assets" / "progress_review_blank.pptx"


def replace_parts(parts, *, hide_agenda=False):
    target = io.BytesIO()
    with ZipFile(TEMPLATE) as original, ZipFile(target, "w") as output:
        if hide_agenda:
            # Isolate non-agenda checks from the sample's unrelated outline.
            agenda = "ppt/slides/slide2.xml"
            root = ET.fromstring(original.read(agenda))
            root.set("show", "0")
            parts = {**parts, agenda: ET.tostring(root)}
        for part in original.namelist():
            output.writestr(part, parts.get(part, original.read(part)))
    target.seek(0)
    return target


class DeckWorkflowTest(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("lxml"), "lxml is required for editing")
    def test_section_progress_uses_final_visible_order_and_separate_runs(self):
        with Deck(TEMPLATE) as original:
            slide = list(original.slides())[3]
            root = original.xml(slide.part)
            root.set("show", "0")
            hidden = replace_parts({slide.part: ET.tostring(root)})
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            source = work / "source.pptx"
            source.write_bytes(hidden.getvalue())
            sections = [{"name": name, "first": start, "last": end,
                         "header": {"placeholder": {"idx": 13}}, "counter_pt": 14}
                        for name, start, end in [("Introduction", 3, 5), ("연구 방법", 6, 6)]]
            plan = work / "plan.json"
            plan.write_text(json.dumps({"sections": sections}), encoding="utf-8")
            target = work / "updated.pptx"
            edit(source, target, plan, "package")
            with Deck(target) as deck, Deck(source) as before:
                slides = list(deck.slides())
                for number, name, counter in [(3, "Introduction", "1/2"), (5, "Introduction", "2/2"),
                                              (6, "연구 방법", "1/1")]:
                    shape = next(s for s in deck.xml(slides[number-1].part).iter(q(P, "sp"))
                                 if s.find(f".//{q(P, 'ph')}[@idx='13']") is not None)
                    runs = shape.findall(f"{q(P, 'txBody')}/{q(A, 'p')}/{q(A, 'r')}")
                    self.assertEqual([r.find(q(A, "t")).text.strip() for r in runs], [name, counter])
                    self.assertEqual(runs[1].find(q(A, "rPr")).get("sz"), "1400")
                different = {part for part in before.parts if before.zip.read(part) != deck.zip.read(part)}
                self.assertEqual(different, {slides[n-1].part for n in (3, 5, 6)})
            sections[1]["first"] = 5
            plan.write_text(json.dumps({"sections": sections}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "overlap"):
                edit(source, work / "overlap.pptx", plan, "package")
            self.assertFalse((work / "overlap.pptx").exists())

    def test_bundle_inventory(self):
        with Deck(TEMPLATE) as deck:
            report = inventory(deck, include_text=True)
        self.assertEqual(report["slide_size"]["aspect_ratio"], "16:9")
        self.assertEqual(len(report["slides"]), 10)
        self.assertEqual(len(report["masters"]), 1)
        scenario = next(shape for shape in report["slides"][6]["shapes"] if shape["kind"] == "table")
        self.assertEqual(scenario["columns"], 5)

    def test_reading_view_keeps_native_body_hierarchy_separate_from_table_and_notes(self):
        with Deck(TEMPLATE) as deck:
            slides = reading_view(deck)["slides"]
            source = inventory(deck, include_text=True)["slides"]
        frames = slides[2]["text_frames"]
        body = next(frame for frame in frames if frame["placeholder"] and frame["placeholder"]["idx"] == "1")
        self.assertEqual([p["level"] for p in body["paragraphs"]][:4], [0, 1, 2, 2])
        self.assertEqual(body["paragraphs"][1]["text"], "[L1 대분류]")
        table_id = next(s["id"] for s in source[7]["shapes"] if s["kind"] == "table")
        self.assertNotIn(table_id, [frame["id"] for frame in slides[7]["text_frames"]])
        self.assertNotIn("notes", slides[7])
        self.assertEqual([slide["id"] for slide in slides], [slide["id"] for slide in source])

    def test_reading_view_excludes_hidden_body_frames(self):
        with Deck(TEMPLATE) as deck:
            slide = list(deck.slides())[2]
            root = deck.xml(slide.part)
            marker = next(node for node in root.iter(q(P, "cNvPr")) if node.get("id") == "5")
            marker.set("hidden", "1")
            changed = replace_parts({slide.part: ET.tostring(root)})
        with Deck(changed) as deck:
            frames = reading_view(deck)["slides"][2]["text_frames"]
        self.assertNotIn("5", [frame["id"] for frame in frames])

    def test_reordered_slides_and_notes_use_actual_numbers(self):
        with Deck(TEMPLATE) as base:
            presentation = base.xml(base.presentation)
            order = presentation.find(q(P, "sldIdLst"))
            order[0], order[2] = order[2], order[0]
            slide = base.xml("ppt/slides/slide3.xml")
            next(slide.iter(q(A, "t"))).text = "Reordered & validated"
            changed = replace_parts({base.presentation: ET.tostring(presentation),
                                     "ppt/slides/slide3.xml": ET.tostring(slide)})
        results = list(pptx_texts(changed))
        self.assertIn(("slide1", "Reordered & validated"), results)
        self.assertTrue(any(location == "notesSlide1" for location, _ in results))

    def test_automatic_slide_number_normalization_only_changes_that_field(self):
        paragraph = ET.fromstring(f"""
          <a:p xmlns:a="{A}">
            <a:r><a:t>Actual value 6, page </a:t></a:r>
            <a:fld type="slidenum"><a:t>5</a:t></a:fld>
          </a:p>""")
        self.assertEqual(paragraph_text(paragraph), "Actual value 6, page 5")
        self.assertEqual(paragraph_text(paragraph, normalize_slide_number=True),
                         "Actual value 6, page [automatic slide number]")

    def test_exact_template_tokens_exclude_numeric_citations(self):
        tokens = template_tokens(TEMPLATE)
        self.assertIn("[논문 제목]", tokens)
        self.assertNotIn("[1]", tokens)
        report = validate(TEMPLATE, tokens=tokens)
        self.assertTrue(any("slide 8:" in text for text in report["problems"]))

    @unittest.skipUnless(importlib.util.find_spec("lxml"), "lxml is required for editing")
    def test_edit_citation_table_cell_notes_and_leave_other_parts_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            plan = work / "plan.json"
            with Deck(TEMPLATE) as base:
                source = inventory(base, include_text=True)
            table = next(shape for shape in source["slides"][7]["shapes"] if shape["kind"] == "table")
            edits = [
                {"shape": {"id": 8}, "row": row, "column": 1, "find": "[논문 제목]",
                 "text": "Submitted QA title [1]" if row == 2 else ""}
                for row, cells in enumerate(table["cells"], 1) if cells[0] == "[논문 제목]"
            ]
            plan.write_text(json.dumps({"slides": [{"slide": 8, "edits": edits,
                "notes": ["[1] QA submission record."]}]}), encoding="utf-8")
            target = work / "edited.pptx"
            self.assertEqual(edit(TEMPLATE, target, plan, "package"), "package")
            with Deck(target) as after, Deck(TEMPLATE) as before:
                self.assertEqual(after.parts, before.parts)
                changed = {part for part in after.parts if after.zip.read(part) != before.zip.read(part)}
                self.assertEqual(changed, {"ppt/slides/slide8.xml", "ppt/notesSlides/notesSlide8.xml"})
            self.assertIn(("notesSlide8", "[1] QA submission record."), list(pptx_texts(target)))
            self.assertEqual(validate(target, TEMPLATE, [8], strict_assets=True,
                                      tokens={"[논문 제목]"})["problems"], [])
            with self.assertRaises(FileExistsError):
                edit(TEMPLATE, target, plan, "package")

    @unittest.skipUnless(importlib.util.find_spec("lxml"), "lxml is required for editing")
    def test_svg_picture_with_fallback_can_be_replaced_by_a_raster(self):
        from package_edit import SVG_BLIP_NS
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            plan = work / "plan.json"
            svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><rect width="8" height="8"/></svg>'
            (work / "figure.svg").write_bytes(svg)
            with ZipFile(TEMPLATE) as archive:
                png = archive.read(next(p for p in archive.namelist() if p.startswith("ppt/media/") and p.endswith(".png")))
            (work / "fallback.png").write_bytes(png)
            operation = {"shape": {"id": 6}, "picture": "figure.svg"}
            entry = {"slides": [{"slide": 4, "edits": [operation]}]}
            vector_deck = work / "vector.pptx"
            plan.write_text(json.dumps(entry), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "PNG fallback"):
                edit(TEMPLATE, vector_deck, plan, "package")
            self.assertFalse(vector_deck.exists())
            operation["fallback"] = "fallback.png"
            plan.write_text(json.dumps(entry), encoding="utf-8")
            edit(TEMPLATE, vector_deck, plan, "package")
            part = "ppt/slides/slide4.xml"
            with Deck(vector_deck) as deck:
                blip = next(blip for blip in deck.xml(part).iter(q(A, "blip"))
                            if blip.find(f".//{q(SVG_BLIP_NS, 'svgBlip')}") is not None)
                vector = blip.find(f".//{q(SVG_BLIP_NS, 'svgBlip')}")
                relationships = deck.relationships(part)
                self.assertEqual(deck.zip.read(relationships[vector.attrib[q(R, "embed")]].target), svg)
                self.assertEqual(deck.zip.read(relationships[blip.attrib[q(R, "embed")]].target), png)
            self.assertEqual(validate(vector_deck, TEMPLATE, [4], strict_assets=True)["problems"], [])
            del operation["fallback"]
            operation["picture"] = "fallback.png"
            plan.write_text(json.dumps(entry), encoding="utf-8")
            raster_deck = work / "raster.pptx"
            edit(vector_deck, raster_deck, plan, "package")
            with Deck(raster_deck) as deck:
                self.assertIsNone(deck.xml(part).find(f".//{q(SVG_BLIP_NS, 'svgBlip')}"))

    @unittest.skipUnless(importlib.util.find_spec("lxml"), "lxml is required for editing")
    def test_ambiguous_edit_does_not_publish_output(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            plan = work / "plan.json"
            plan.write_text(json.dumps({"slides": [{"slide": 8, "edits": [
                {"shape": {"name": "invented shape"}, "paragraph": 1, "text": "Missing target"},
            ]}]}), encoding="utf-8")
            target = work / "edited.pptx"
            with self.assertRaisesRegex(ValueError, "found 0"):
                edit(TEMPLATE, target, plan, "package")
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
