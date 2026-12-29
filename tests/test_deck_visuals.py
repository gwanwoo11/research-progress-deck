import unittest
from xml.etree import ElementTree as ET

from test_deck_workflow import TEMPLATE, replace_parts
from deck_package import A, Deck, q
from validate_deck import validate


class DeckVisualTest(unittest.TestCase):
    def test_long_run_and_flow_table_need_specific_review(self):
        with Deck(TEMPLATE) as deck:
            root = deck.xml("ppt/slides/slide7.xml")
            root.find(f".//{q(A, 'tbl')}//{q(A, 't')}").text = "정보 흐름도"
            result = validate(replace_parts({"ppt/slides/slide7.xml": ET.tostring(root)}))
        report = result["visual_review"]
        self.assertEqual(report["table_slides"], [7, 8, 9])
        self.assertIn("flow or structure", " ".join(report["review_slides"]["7"]))
        self.assertIn("consecutive", " ".join(report["review_slides"]["8"]))
        self.assertEqual(result["problems"], [])

    def test_hidden_slide_is_not_a_table_candidate(self):
        with Deck(TEMPLATE) as deck:
            part = "ppt/slides/slide8.xml"
            root = deck.xml(part)
            root.set("show", "0")
            report = validate(replace_parts({part: ET.tostring(root)}))
        self.assertEqual(report["visual_review"]["table_slides"], [7, 9])
        self.assertEqual(set(report["visual_review"]["review_slides"]), {"4", "5", "6"})

    def test_review_must_cover_flagged_slides_in_scope(self):
        from deck_visuals import review_problems
        flags = {"3": ["review a table"], "4": ["review a table"]}
        reasons = [{"slides": [3], "reason": "Two readers compare exact row totals."}]
        self.assertEqual(list(review_problems(flags, {3}, reasons)), [])
        self.assertIn("slide 4", next(review_problems(flags, {3, 4}, reasons)))
        with self.assertRaises(ValueError):
            list(review_problems(flags, {3}, [{"slides": [3], "reason": "-"}]))

    def test_background_and_palette_checks(self):
        from deck_visuals import svg_checks
        def issues(rect, color):
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 60">{rect}<path d="M2 2L7 8" stroke="{color}"/></svg>'
            return " ".join(svg_checks(svg.encode(), {"#123456"}))
        self.assertEqual(issues('<rect width="100%" height="100%" fill="none"/>', "#123456"), "")
        self.assertIn("background", issues('<rect width="80" height="60" fill="white"/>', "#123456"))
        self.assertIn("palette", issues("", "#EA1356"))
        self.assertIn("background", issues('<rect width="100%" height="100%" style="fill:#fff"/>', "#123456"))

    def test_review_cannot_excuse_missing_art_or_embedded_filler(self):
        from deck_visuals import review_problems, svg_checks
        issues = list(svg_checks(b'<svg><text>Key takeaway: hidden recap</text></svg>', set()))
        issues.append("missing embedded SVG")
        issues.extend(svg_checks(b'<svg><rect width="100%" height="100%" /></svg>', set()))
        reasons = [{"slides": [3], "reason": "The reference layout has a wide panel."}]
        problems = list(review_problems({"3": issues}, {3}, reasons))
        for term in ("recap", "missing embedded SVG", "opaque SVG background"):
            self.assertIn(term, " ".join(problems))
        self.assertEqual(list(review_problems({"3": issues}, {4}, reasons)), [])
        legacy = list(review_problems({"3": issues + ["check placement"]}, {3}, [], require_review=False))
        self.assertIn("recap", " ".join(legacy))
        self.assertNotIn("check placement", " ".join(legacy))

    def test_svg_numbers_and_units(self):
        from deck_visuals import svg_checks
        svg = b'<svg width="80px" height="60px"><rect width="80.0" height="60"/></svg>'
        self.assertIn("background", " ".join(svg_checks(svg, set())))
        self.assertIn("unreadable", " ".join(svg_checks(b'<html/>', set())))

    def test_layout_before_and_after(self):
        from deck_visuals import side_by_side
        def box(x, y, w, h):
            return {"off": {"x": x, "y": y}, "ext": {"cx": w, "cy": h}}
        left, right = box(5, 10, 50, 60), box(56, 10, 40, 60)
        self.assertTrue(side_by_side(left, right))
        self.assertFalse(side_by_side(right, left))
        self.assertFalse(side_by_side(left, box(5, 75, 90, 20)))
