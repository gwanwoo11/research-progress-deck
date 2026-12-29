"""Check PPTX relationships, unresolved template tokens and unchanged slides."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import BadZipFile

from deck_inventory import inventory_shapes, layout_info
from deck_package import A, Deck, paragraph_text, q
from deck_requirements import review
from deck_visuals import audit, review_problems
from slide_cleanliness import check_slide, original_boxes, requested_text

BRACKET = re.compile(r"\[([^\[\]\r\n]+)\]")
CITATION = re.compile(r"\d+(?:\s*[,–—-]\s*\d+)*")
ASSETS = {"audio", "video", "media", "image", "chart", "chartEx", "package", "oleObject",
          "diagramData", "diagramLayout", "diagramColors", "diagramQuickStyle", "diagramDrawing"}
CHART_ASSETS = ASSETS | {"chartStyle", "chartColorStyle"}


def source_part(rels):
    if rels == "_rels/.rels":
        return ""
    path = PurePosixPath(rels)
    return str(path.parent.parent / path.name.removesuffix(".rels"))


def package_problems(deck):
    problems = []
    bad_file = deck.zip.testzip()
    if bad_file is not None:
        problems.append(f"CRC error: {bad_file}")
    if len(deck.zip.namelist()) != len(deck.parts):
        problems.append("duplicate ZIP parts")
    if "[Content_Types].xml" not in deck.parts:
        problems.append("missing [Content_Types].xml")
    else:
        deck.xml("[Content_Types].xml")
    for part in sorted(deck.parts):
        if part.endswith(".xml"):
            deck.xml(part)
        if part.endswith(".rels"):
            owning_part = source_part(part)
            root = deck.xml(part)
            ids = [element.get("Id") for element in root]
            if None in ids or len(set(ids)) != len(ids):
                problems.append(f"{part}: missing or duplicate relationship ids")
            if owning_part and owning_part not in deck.parts:
                problems.append(f"{part}: missing relationship owner {owning_part}")
            for rel_id, relationship in deck.relationships(owning_part).items():
                if not relationship.external and relationship.target not in deck.parts:
                    problems.append(f"{part}: {rel_id} points to missing {relationship.target}")
    slides = list(deck.slides())
    if not slides:
        problems.append("presentation has no slides")
    if not deck.size() or min(deck.size()) <= 0:
        problems.append("presentation has no valid slide size")
    if len({slide.id for slide in slides}) != len(slides) or len({slide.part for slide in slides}) != len(slides):
        problems.append("duplicate slide ids or slide parts in presentation order")
    for slide in slides:
        if slide.layout is None or slide.master is None:
            problems.append(f"slide {slide.number}: layout or master is missing")
        if slide.notes and deck.related(slide.notes, "slide") != slide.part:
            problems.append(f"slide {slide.number}: notes point to a different slide")
    return problems


def paragraphs(deck, slide):
    yield from (paragraph_text(p) for p in deck.xml(slide.part).iter(q(A, "p")))


def template_tokens(path):
    with Deck(path) as deck:
        return {match.group(0) for slide in deck.slides() for text in paragraphs(deck, slide)
                for match in BRACKET.finditer(text) if not CITATION.fullmatch(match.group(1).strip())}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def asset_signature(deck, part, seen=()):
    if part in seen:
        return None
    signature = digest(deck.zip.read(part))
    children = [
        (rel.kind, asset_signature(deck, rel.target, (*seen, part)))
        for rel in deck.relationships(part).values()
        if not rel.external and rel.kind in CHART_ASSETS
    ]
    return signature, sorted(children, key=repr)


def object_signature(deck, owner):
    relationships = {
        relation_id: (rel.kind, rel.target if rel.external else asset_signature(deck, rel.target))
        for relation_id, rel in deck.relationships(owner).items()
        if rel.kind in ASSETS
    }

    def assignments(shapes):
        return [
            (sorted((relationships[rel] for rel in shape.get("relationship_ids", []) if rel in relationships),
                    key=repr), assignments(shape.get("children", [])))
            for shape in shapes
        ]

    return (sorted(relationships.values(), key=repr),
            assignments(inventory_shapes(deck.xml(owner), include_text=False)))


def shapes_signature(shapes):
    result = []
    for shape in shapes:
        summary = {key: value for key, value in shape.items()
                   if key not in {"id", "relationship_ids", "children"}}
        if "children" in shape:
            summary["children"] = shapes_signature(shape["children"])
        result.append(summary)
    return result


def slide_signature(deck, slide):
    root = deck.xml(slide.part)
    return (
        root.get("show") not in {"0", "false"},
        shapes_signature(inventory_shapes(root, True, normalize_slide_number=True)),
        deck.notes_body(slide.notes),
        layout_info(deck.xml(slide.layout)) if slide.layout else None,
        deck.theme_colors(slide.theme), deck.color_map(slide),
    )


def compare_baseline(deck, baseline, changed, allow_reorder, allow_removed, strict_assets):
    original_by_id = {slide.id: slide for slide in baseline.slides()}
    output_by_id = {slide.id: slide for slide in deck.slides()}
    invalid = changed - {slide.number for slide in original_by_id.values()}
    if invalid:
        raise ValueError(f"not original slide numbers: {sorted(invalid)}")
    problems = []
    if deck.size() != baseline.size():
        problems.append("slide size changed from original")
    original_order = [slide_id for slide_id in original_by_id if slide_id in output_by_id]
    expected_order = [slide_id for slide_id in output_by_id if slide_id in original_by_id]
    if not allow_reorder and original_order != expected_order:
        problems.append("existing slides were reordered")
    output_scope, pairs = set(), []
    for slide_id, original in original_by_id.items():
        output = output_by_id.get(slide_id)
        if output is None:
            if not allow_removed:
                problems.append(f"original slide {original.number} (id {slide_id}) was removed")
        elif original.number in changed:
            output_scope.add(output.number)
        else:
            pairs.append((original.number, output.number))
            if slide_signature(deck, output) != slide_signature(baseline, original):
                problems.append(f"original slide {original.number} (id {slide_id}) changed outside the requested scope")
            if strict_assets and object_signature(deck, output.part) != object_signature(baseline, original.part):
                problems.append(f"original slide {original.number} (id {slide_id}) has different linked objects")
    output_scope.update(slide.number for slide_id, slide in output_by_id.items()
                        if slide_id not in original_by_id)
    return problems, output_scope, pairs


def compare_renders(before, after, pairs, prefix):
    from PIL import Image, ImageChops

    problems = []
    for original, updated in pairs:
        with (Image.open(before / f"{prefix}{original:02d}.png") as left,
              Image.open(after / f"{prefix}{updated:02d}.png") as right):
            if left.size != right.size or ImageChops.difference(left.convert("RGB"), right.convert("RGB")).getbbox():
                problems.append(f"unchanged slide differs visually: original {original}, output {updated}")
    return problems


def validate(path, original=None, changed=(), allow_reorder=False, allow_removed=False,
             strict_assets=False, tokens=(), previews=None, prefix="p", *, requirements=None,
             korean_style=False, previous_requirements=None, first_record=False):
    if previous_requirements is not None and requirements is None:
        raise ValueError("--previous-requirements requires --requirements")
    if first_record and previous_requirements is not None:
        raise ValueError("--first-record cannot be used with --previous-requirements")
    if first_record and (original is None or requirements is None):
        raise ValueError("--first-record requires both --original and --requirements")
    if original is not None and requirements is not None and previous_requirements is None and not first_record:
        raise ValueError("revision requires --previous-requirements or --first-record if no prior record exists")
    with Deck(path) as deck:
        problems = package_problems(deck)
        slides = list(deck.slides())
        originals = None
        if original:
            with Deck(original) as baseline:
                originals = original_boxes(baseline)
                baseline_problems, scope, pairs = compare_baseline(
                    deck, baseline, set(changed), allow_reorder, allow_removed, strict_assets)
            problems.extend(baseline_problems)
            if previews:
                problems.extend(compare_renders(*previews, pairs, prefix))
        else:
            scope = {slide.number for slide in slides}
        record = json.loads(requirements.read_text(encoding="utf-8-sig")) if requirements is not None else None
        if requirements is not None and not isinstance(record, dict):
            raise ValueError("expected a requirements object")
        for slide in slides:
            if slide.number not in scope:
                continue
            found = set()
            for text in paragraphs(deck, slide):
                found.update(token for token in tokens if token in text)
            if found:
                problems.append(f"slide {slide.number}: unresolved template tokens: {', '.join(sorted(found))}")
        report = {"slides": len(slides), "checked_output_slides": sorted(scope), "problems": problems}
        if requirements is not None or korean_style:
            report.update(review(deck, slides, scope, record, korean_style, problems, previous_requirements))
        allowed = requested_text(record or {})
        for slide in slides:
            if slide.number in scope:
                problems.extend(check_slide(deck, slide, allowed, originals))
        report["visual_review"] = audit(deck, slides)
        problems.extend(review_problems(report["visual_review"]["review_slides"], scope,
                                        (record or {}).get("visual_review", []),
                                        require_review="brief" in (record or {})))
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("--requirements", type=Path, help="check the final talk against its requirements JSON")
    parser.add_argument("--previous-requirements", type=Path, help="check prior requirements and their checks")
    parser.add_argument("--first-record", action="store_true",
                        help="the original PPTX has no previous requirements record")
    parser.add_argument("--korean-style", action="store_true", help="flag Korean sentence endings in visible text")
    parser.add_argument("--original", type=Path, help="original PPTX for in-place edits, not a content reference")
    parser.add_argument("--changed", nargs="+", type=int, default=[], help="original slide numbers allowed to change")
    parser.add_argument("--allow-reorder", action="store_true")
    parser.add_argument("--allow-removed", action="store_true")
    parser.add_argument("--strict-assets", action="store_true", help="also compare linked image/chart/workbook bytes")
    parser.add_argument("--placeholders-from", type=Path, action="append", default=[],
                        help="collect bracketed tokens from this template, ignoring numeric citations")
    parser.add_argument("--token", action="append", default=[], help="also flag this exact nonempty token")
    parser.add_argument("--before-previews", type=Path)
    parser.add_argument("--after-previews", type=Path)
    parser.add_argument("--prefix", default="p", help="prefix used by both preview runs")
    args = parser.parse_args()
    if bool(args.before_previews) != bool(args.after_previews) or (args.before_previews and not args.original):
        parser.error("visual comparison requires --original and both preview directories")
    if args.changed and not args.original:
        parser.error("--changed requires --original")
    if any(not token for token in args.token):
        parser.error("--token requires nonempty text")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        tokens = set(args.token)
        for template in args.placeholders_from:
            tokens.update(template_tokens(template))
        previews = (args.before_previews, args.after_previews) if args.before_previews else None
        report = validate(args.deck, args.original, args.changed, args.allow_reorder, args.allow_removed,
                          args.strict_assets, tokens, previews, args.prefix,
                          requirements=args.requirements, korean_style=args.korean_style,
                          previous_requirements=args.previous_requirements, first_record=args.first_record)
    except (OSError, ValueError, KeyError, ET.ParseError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report["problems"])


if __name__ == "__main__":
    sys.exit(main())
