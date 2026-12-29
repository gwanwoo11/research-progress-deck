"""Inventory the slide roles and editable slots in a PowerPoint package as JSON."""
import argparse
import json
import math
import sys
from copy import copy
from zipfile import BadZipFile

from deck_package import A, P, R, Deck, local, paragraph_text, q

MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
SHAPES = {"sp": "text", "pic": "picture", "graphicFrame": "object",
          "grpSp": "group", "cxnSp": "connector", "contentPart": "content"}
EMPLACEMENTS = ("off", "ext", "chOff", "chExt")
EMU_PER_INCH = 914400


def bounds(shape):
    transform = shape.find(q(P, "xfrm"))
    if transform is None:
        for container in (q(P, "spPr"), q(P, "grpSpPr")):
            transform = shape.find(f"{container}/{q(A, 'xfrm')}")
            if transform is not None:
                break
    if transform is None:
        return None
    return {
        "attributes": transform.attrib,
        **{local(item.tag): {key: int(value) for key, value in item.attrib.items()}
           for item in transform if local(item.tag) in EMPLACEMENTS},
    }


def explicit_style(properties):
    if properties is None:
        return {}
    fonts = {local(font.tag): font.get("typeface") for font in properties if font.get("typeface")}
    attrs = {key: value for key, value in properties.attrib.items()
             if key in {"sz", "b", "i", "u", "baseline", "spc"}}
    return {**attrs, **fonts}


def text_styles(shape):
    styled = []
    for paragraph in shape.iter(q(A, "p")):
        applied = []
        for node in paragraph:
            if node.tag in {q(A, "r"), q(A, "fld"), q(A, "br")} and (node.tag == q(A, "br") or paragraph_text(node)):
                style = explicit_style(node.find(q(A, "rPr")))
                if not applied or applied[-1] != style:
                    applied.append(style)
        default = explicit_style(paragraph.find(f"{q(A, 'pPr')}/{q(A, 'defRPr')}"))
        end = explicit_style(paragraph.find(q(A, "endParaRPr")))
        # PowerPoint may omit a paragraph ending style that repeats its last run.
        if applied and end == applied[-1]:
            end = {}
        styled.append({"runs": applied, "paragraph_default": default, "paragraph_end": end})
    return styled if any(entry["paragraph_default"] or entry["paragraph_end"] or any(entry["runs"])
                         for entry in styled) else []


def shape_record(shape, include_text, normalize_slide_number):
    tag = local(shape.tag)
    if tag not in SHAPES:
        return None
    properties = shape.find(f"./*/{q(P, 'cNvPr')}")
    placeholder = shape.find(f"./*/{q(P, 'nvPr')}/{q(P, 'ph')}")
    record = {"id": properties.get("id") if properties is not None else None,
              "name": properties.get("name") if properties is not None else None,
              "kind": SHAPES[tag], "transform_emu": bounds(shape)}
    if placeholder is not None:
        # idx 0 and type obj are the PowerPoint defaults when omitted.
        record["placeholder"] = {"type": "obj", "idx": "0", **placeholder.attrib}
    if include_text:
        paragraphs = shape.findall(f"{q(P, 'txBody')}/{q(A, 'p')}")
        if paragraphs:
            record["paragraphs"] = [paragraph_text(p, normalize_slide_number) for p in paragraphs]
        if tag != "grpSp" and (styled := text_styles(shape)):
            record["explicit_text_styles"] = styled
    if tag == "graphicFrame":
        data = shape.find(f"./{q(A, 'graphic')}/{q(A, 'graphicData')}")
        if data is not None:
            uri = data.get("uri", "")
            record["kind"] = local(data[0].tag) if len(data) else "object"
            record["object_uri"] = uri
            table = data.find(q(A, "tbl"))
            if table is not None:
                rows = table.findall(q(A, "tr"))
                columns = table.findall(f"{q(A, 'tblGrid')}/{q(A, 'gridCol')}")
                record["kind"] = "table"
                record["rows"], record["columns"] = len(rows), len(columns)
                if include_text:
                    record["cells"] = [
                        ["\n".join(paragraph_text(p) for p in cell.iter(q(A, "p")))
                         for cell in row.findall(q(A, "tc"))] for row in rows]
    if tag == "pic":
        crop = shape.find(f"./{q(P, 'blipFill')}/{q(A, 'srcRect')}")
        if crop is not None:
            record["crop"] = crop.attrib
    if tag == "grpSp":
        record["children"] = shape_records(shape, include_text, normalize_slide_number)
    else:
        relation_ids = sorted({value for node in shape.iter() for key, value in node.attrib.items()
                               if key in {q(R, "id"), q(R, "embed"), q(R, "link")}})
        if relation_ids:
            record["relationship_ids"] = relation_ids
    return record


def selected_children(container):
    """Read the first Choice, or Fallback when absent, without altering cached XML."""
    for node in container:
        if node.tag == q(MC, "AlternateContent"):
            branch = node.find(q(MC, "Choice"))
            if branch is None:
                branch = node.find(q(MC, "Fallback"))
            if branch is not None:
                yield from selected_children(branch)
        elif node.find(f".//{q(MC, 'AlternateContent')}") is not None:
            # Consumers also walk descendants directly, including table cells and runs.
            selected = copy(node)
            selected[:] = list(selected_children(node))
            yield selected
        else:
            yield node


def shape_records(container, include_text, normalize_slide_number=False):
    return [record for shape in selected_children(container)
            if (record := shape_record(shape, include_text, normalize_slide_number)) is not None]


def inventory_shapes(root, include_text, normalize_slide_number=False):
    tree = root.find(f"./{q(P, 'cSld')}/{q(P, 'spTree')}")
    return shape_records(tree, include_text, normalize_slide_number) if tree is not None else []


def layout_info(root):
    common = root.find(q(P, "cSld"))
    return {"name": (common.get("name") or root.get("matchingName")) if common is not None else None,
            "type": root.get("type")}


def inventory(deck, include_text=False):
    report = {"slide_size": None, "masters": [], "slides": []}
    size = deck.size()
    if size and all(size):
        width, height = size
        divisor = math.gcd(width, height)
        report["slide_size"] = {
            "width_emu": width, "height_emu": height,
            "width_inches": round(width / EMU_PER_INCH, 4),
            "height_inches": round(height / EMU_PER_INCH, 4),
            "aspect_ratio": f"{width // divisor}:{height // divisor}",
        }
    for index, (master_id, master) in enumerate(deck.masters(), 1):
        theme = deck.related(master, "theme")
        theme_part = deck.xml(theme).find(f".//{q(A, 'fontScheme')}") if theme else None
        fonts = {}
        if theme_part is not None:
            for family in theme_part:
                if local(family.tag) in {"majorFont", "minorFont"}:
                    fonts[local(family.tag)] = {
                        font.get("script") if local(font.tag) == "font" else local(font.tag): font.get("typeface")
                        for font in family if font.get("typeface")
                    }
        report["masters"].append({
            "index": index, "id": master_id, "part": master,
            "theme": theme, "theme_colors": deck.theme_colors(theme), "theme_fonts": fonts,
            "referenced_colors": dict(deck.colors_used([master])),
            "shapes": inventory_shapes(deck.xml(master), include_text),
            "layouts": [
                {"index": layout_number, "id": layout_id, "part": layout,
                 **layout_info(deck.xml(layout)), "shapes": inventory_shapes(deck.xml(layout), include_text)}
                for layout_number, (layout_id, layout) in enumerate(deck.layouts(master), 1)
            ],
        })
    for slide in deck.slides():
        root = deck.xml(slide.part)
        scheme = deck.theme_colors(slide.theme)
        report["slides"].append({
            "number": slide.number, "id": slide.id, "part": slide.part,
            "hidden": root.get("show") in {"0", "false"},
            "layout": slide.layout, "master": slide.master,
            "theme_map": {role: scheme.get(slot) for role, slot in deck.color_map(slide).items()},
            "referenced_colors": dict(deck.colors_used([slide.part, slide.layout, slide.master])),
            "theme_override": next((override for part in (slide.part, slide.layout, slide.master)
                                    if (override := deck.related(part, "themeOverride"))), None),
            "shapes": inventory_shapes(root, include_text),
            "notes": deck.notes_body(slide.notes) if include_text else bool(slide.notes),
        })
    return report


def visible_text_shapes(tree, *, include_tables=False):
    for shape in selected_children(tree):
        properties = shape.find(f"./*/{q(P, 'cNvPr')}")
        if properties is not None and properties.get("hidden") in {"1", "true"}:
            continue
        if shape.tag == q(P, "sp"):
            yield shape
        elif include_tables and shape.tag == q(P, "graphicFrame") and shape.find(f".//{q(A, 'tbl')}") is not None:
            yield shape
        elif shape.tag == q(P, "grpSp"):
            yield from visible_text_shapes(shape, include_tables=include_tables)


def reading_view(deck):
    """Return native slide text by frame, excluding notes and embedded displays."""
    slides = []
    for slide in deck.slides():
        root = deck.xml(slide.part)
        frames = []
        tree = root.find(f"./{q(P, 'cSld')}/{q(P, 'spTree')}")
        for shape in visible_text_shapes(tree if tree is not None else ()):
            body = shape.find(q(P, "txBody"))
            if body is None:
                continue
            paragraphs = []
            for paragraph in body.findall(q(A, "p")):
                value = paragraph_text(paragraph)
                if value.strip():
                    style = paragraph.find(q(A, "pPr"))
                    level = style.get("lvl", "0") if style is not None else "0"
                    paragraphs.append({"level": int(level), "text": value})
            if not paragraphs:
                continue
            properties = shape.find(f"{q(P, 'nvSpPr')}/{q(P, 'cNvPr')}")
            marker = shape.find(f"{q(P, 'nvSpPr')}/{q(P, 'nvPr')}/{q(P, 'ph')}")
            frames.append({
                "id": properties.get("id") if properties is not None else None,
                "name": properties.get("name") if properties is not None else None,
                "placeholder": {"type": "obj", "idx": "0", **marker.attrib} if marker is not None else None,
                "transform_emu": bounds(shape),
                "paragraphs": paragraphs,
            })
        slides.append({"number": slide.number, "id": slide.id,
                       "hidden": root.get("show") in {"0", "false"}, "text_frames": frames})
    return {"slides": slides}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reading-view", action="store_true", help="list native slide text by frame and paragraph level for body review")
    mode.add_argument("--include-text", action="store_true", help="include slide text, table cells and speaker notes")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with Deck(args.deck) as deck:
            report = reading_view(deck) if args.reading_view else inventory(deck, args.include_text)
            print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, BadZipFile) as error:
        parser.exit(1, f"{args.deck}: {error}\n")


if __name__ == "__main__":
    main()
