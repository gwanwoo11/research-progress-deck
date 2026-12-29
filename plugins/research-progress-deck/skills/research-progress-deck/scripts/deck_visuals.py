"""Surface visual choices that need a slide-specific explanation or a redesign."""
from collections import defaultdict
from itertools import groupby
import re
from xml.etree import ElementTree as ET

from deck_inventory import bounds, selected_children
from deck_package import A, P, R, local, paragraph_text, q
from deck_requirements import substantive
from slide_cleanliness import copy_flags, frames

SVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
RELATION = re.compile(
    r"흐름|구조도|체계도|구성도|전달\s*경로|아키텍처|처리\s*단계|상호작용|"
    r"\b(flow(?:chart)?|workflow|architecture|handoff|hierarchy|pipeline|data path)\b", re.I)


def side_by_side(body, picture):
    text, visual = body["off"], picture["off"]
    left, right = body["ext"], picture["ext"]
    top = max(text["y"], visual["y"])
    bottom = min(text["y"] + left["cy"], visual["y"] + right["cy"])
    return (text["x"] < visual["x"] and text["x"] + .95 * left["cx"] <= visual["x"]
            and bottom - top >= .5 * min(left["cy"], right["cy"]))


def spans_canvas(value, target):
    if value == "100%":
        return True
    if not value or not target:
        return False
    try:
        return float(value.removesuffix("px")) >= float(target.removesuffix("px"))
    except ValueError:
        return False


def svg_checks(data, palette):
    try:
        svg = ET.fromstring(data)
    except ET.ParseError:
        yield "unreadable SVG"
        return
    if local(svg.tag) != "svg":
        yield "unreadable SVG"
        return
    view = re.split(r"[,\s]+", svg.get("viewBox", "").strip())
    size = view[2:] if len(view) == 4 else [svg.get("width"), svg.get("height")]
    colors = set()
    for el in svg.iter():
        attrs = dict(el.attrib)
        for pair in el.get("style", "").split(";"):
            key, sep, val = pair.partition(":")
            if sep:
                attrs[key.strip()] = val.strip()
        if local(el.tag) == "text":
            yield from copy_flags("".join(el.itertext()))
        if local(el.tag) == "rect":
            dims = [attrs.get(dim) for dim in ("width", "height")]
            if (all(spans_canvas(d, target) for d, target in zip(dims, size))
                    and attrs.get("fill", "black") not in {"none", "transparent"}
                    and attrs.get("opacity", "1") not in {"0", "0.0"}
                    and attrs.get("fill-opacity", "1") not in {"0", "0.0"}):
                yield "opaque SVG background: export a transparent canvas"
        for key in ("fill", "stroke"):
            color = attrs.get(key, "").upper()
            if re.fullmatch(r"#[0-9A-F]{6}", color) and len(set(re.findall("..", color[1:]))) > 1:
                colors.add(color)
    if colors and palette and colors.isdisjoint(palette):
        yield "SVG colors do not match the deck palette"


def objects(tree):
    for shape in selected_children(tree):
        props = shape.find(f"./*/{q(P, 'cNvPr')}")
        if props is not None and props.get("hidden") in {"1", "true"}:
            continue
        if shape.tag == q(P, "grpSp"):
            yield from objects(shape)
        elif shape.tag in (q(P, "graphicFrame"), q(P, "pic")):
            yield shape


def audit(deck, slides):
    visible, tables, charts, vectors = [], [], [], []
    flags = defaultdict(set)
    size = deck.size()
    for slide in slides:
        number = slide.number
        root = deck.xml(slide.part)
        tree = root.find(f"./{q(P, 'cSld')}/{q(P, 'spTree')}")
        if root.get("show") in {"0", "false"} or tree is None:
            continue
        visible.append(number)
        body = []
        texts = []
        for shape, _, _, role in frames(deck, slide):
            texts.extend(paragraph_text(p) for p in shape.iter(q(A, "p")))
            if role in {"body", "obj"} and shape.tag == q(P, "sp"):
                box = bounds(shape)
                if box and "off" in box and "ext" in box:
                    body.append(box)
        relation = any(RELATION.search(t) for t in texts)
        for obj in objects(tree):
            if obj.find(f".//{q(A, 'tbl')}") is not None:
                tables.append(number)
                if relation:
                    flags[number].add("flow or structure in a table: compare with a diagram")
                continue
            if any(local(e.tag) == "chart" for e in obj.iter()):
                charts.append(number)
                continue
            if obj.tag != q(P, "pic"):
                continue
            pic = bounds(obj)
            panel = True
            if pic and "ext" in pic and size:
                ext = pic["ext"]
                panel = ext["cx"] * ext["cy"] >= size[0] * size[1] * .05
                if panel and body and "off" in pic and not any(side_by_side(b, pic) for b in body):
                    flags[number].add("check left body / right figure placement")
            vector = obj.find(f".//{q(SVG_NS, 'svgBlip')}")
            if vector is None:
                if panel and relation:
                    flags[number].add("check whether this flow or structure needs a transparent SVG")
                continue
            vectors.append(number)
            rel = deck.relationships(slide.part).get(vector.get(q(R, "embed")))
            if not rel or rel.external or rel.target not in deck.parts:
                flags[number].add("missing embedded SVG")
                continue
            palette = set(deck.theme_colors(slide.theme).values())
            palette.update(deck.colors_used([slide.part, slide.layout, slide.master]))
            for finding in svg_checks(deck.zip.read(rel.target), palette):
                if panel or finding.startswith(("unrequested", "unreadable")):
                    flags[number].add(finding)

    table_pages = set(tables)
    for is_table, pages in groupby(visible, key=table_pages.__contains__):
        run = list(pages)
        if is_table and len(run) >= 3:
            for n in run:
                flags[n].add("three or more consecutive table slides")
    if len(table_pages) >= 3 and len(table_pages) * 2 >= len(visible):
        for n in table_pages:
            flags[n].add("tables on at least half the visible slides")
    return {"visible_slides": len(visible), "table_slides": sorted(table_pages),
            "chart_slides": sorted(set(charts)), "svg_slides": sorted(set(vectors)),
            "review_slides": {str(n): sorted(flags[n]) for n in sorted(flags)}}


def review_problems(flags, scope, reasons, *, require_review=True):
    if not isinstance(reasons, list):
        raise ValueError("visual_review must be a list")
    reviewed = set()
    for entry in reasons:
        if (not isinstance(entry, dict) or not isinstance(entry.get("slides"), list)
                or not entry["slides"] or any(type(n) is not int or n < 1 for n in entry["slides"])
                or not substantive(entry.get("reason"))):
            raise ValueError("visual_review needs slide numbers and a specific reason")
        reviewed.update(entry["slides"])
    for number, issues in flags.items():
        if int(number) not in scope:
            continue
        for issue in issues:
            if (issue.startswith(("missing embedded SVG", "unreadable SVG", "unrequested recap",
                                  "unrequested disclaimer"))
                    or require_review and issue.startswith("opaque SVG background")):
                yield f"slide {number}: fix artwork: {issue}"
            elif require_review and int(number) not in reviewed:
                yield f"slide {number}: visual review required: {issue}"
