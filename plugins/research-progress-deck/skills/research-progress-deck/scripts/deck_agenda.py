"""Compare the agreed chapter list with the visible agenda and each running header."""
import re
import unicodedata

from agenda_presets import default_headings
from deck_inventory import reading_view


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def positive(value):
    return type(value) is int and value > 0


AGENDA_TITLES = {"목차", "차례", "agenda", "contents", "table of contents", "outline"}


def frame_lines(page, shape_id, size, fail, header=False):
    frames = [frame for frame in page["text_frames"] if frame["id"] == str(shape_id)]
    if len(frames) != 1:
        return []
    frame = frames[0]
    box = frame["transform_emu"] or {}
    if size and "off" in box and "ext" in box:
        x, y = box["off"]["x"], box["off"]["y"]
        w, h = box["ext"]["cx"], box["ext"]["cy"]
        location = f"slide {page['number']} shape {shape_id}"
        if w <= 0 or h <= 0 or x >= size[0] or y >= size[1] or x + w <= 0 or y + h <= 0:
            fail(f"{location} is outside the canvas")
        if header and y > size[1] * .25:
            fail(f"{location} is outside the header area")
    return [clean(p["text"]) for p in frame["paragraphs"]]


def validate_agenda(deck, agenda, problems, approved):
    report = {"headings": [], "checked_headers": []}

    def fail(message):
        problems.append(f"agenda: {message}")
        return report

    if not isinstance(agenda, dict):
        return fail("record the approved chapters and their slide ranges before delivery")
    kind, lang = agenda.get("kind"), agenda.get("language")
    if not isinstance(kind, str) or not isinstance(lang, str):
        return fail("set kind and language")
    try:
        defaults = default_headings(kind, lang)
    except ValueError as error:
        return fail(error)
    sections = agenda.get("sections")
    limit = agenda.get("limit", 5)
    if not isinstance(sections, list) or not sections:
        return fail("missing chapters")
    if not positive(limit) or len(sections) > limit:
        return fail("chapter count exceeds the agenda limit or limit is invalid")
    for section in sections:
        if (not isinstance(section, dict) or not isinstance(section.get("name"), str)
                or not section["name"].strip() or len(section["name"].splitlines()) != 1
                or not positive(section.get("first")) or not positive(section.get("last"))
                or section["last"] < section["first"]):
            return fail("each chapter needs one heading and an ordered first and last slide")
    names = [clean(section["name"]) for section in sections]
    report["headings"] = names
    if len({name.casefold() for name in names}) != len(names):
        return fail("duplicate chapter headings")
    if (names != defaults or limit > 5) and not approved:
        fail("nonstandard chapters or limit need a specific user or template source")
    slide, ids = agenda.get("slide"), agenda.get("shape_ids")
    if not positive(slide) or not isinstance(ids, list) or not ids or not all(map(positive, ids)):
        return fail("provide the agenda slide and its ordered shape_ids")
    if len(set(ids)) != len(ids):
        return fail("duplicate agenda shape ID")
    pages = {p["number"]: p for p in reading_view(deck)["slides"] if not p["hidden"]}
    if slide not in pages:
        return fail(f"slide {slide} missing or hidden")
    size = deck.size()
    rows = [frame_lines(pages[slide], sid, size, fail) for sid in ids]
    actual = [text for group in rows for text in group]
    report["entries"] = actual
    expected = [f"{i}. {name}" for i, name in enumerate(names, 1)]
    if not all(rows) or actual not in (names, expected):
        fail(f"slide {slide} expected {expected}, found {actual}")
    selected = set(map(str, ids))
    for frame in pages[slide]["text_frames"]:
        role = (frame["placeholder"] or {}).get("type")
        if frame["id"] in selected or role in {"sldNum", "dt", "ftr"}:
            continue
        for p in frame["paragraphs"]:
            label = clean(p["text"]).casefold()
            if label not in AGENDA_TITLES and label != str(slide):
                fail(f"slide {slide} contains an unlisted entry in shape {frame['id']}")
    body = [n for n in pages if n > slide]
    outside = agenda.get("outside", [])
    if not isinstance(outside, list) or not all(positive(n) and n in body for n in outside):
        return fail("outside must list visible appendix or closing slide numbers")
    if outside and not approved:
        fail("excluded slides need a specific source for the agreed layout")
    body = [n for n in body if n not in outside]
    groups = [[n for n in body if s["first"] <= n <= s["last"]] for s in sections]
    if ([n for group in groups for n in group] != body or
            any(not group or (group[0], group[-1]) != (s["first"], s["last"])
                for s, group in zip(sections, groups))):
        return fail("chapter coverage must include every visible body slide exactly once in order")
    for heading, section, numbers in zip(expected, sections, groups):
        sid = section.get("header_id", agenda.get("header_id"))
        if not positive(sid):
            return fail(f"missing header_id for {heading}")
        for index, number in enumerate(numbers, 1):
            lines = frame_lines(pages[number], sid, size, fail, header=True)
            wanted = f"{heading} {index}/{len(numbers)}"
            report["checked_headers"].append(number)
            if len(lines) != 1 or re.sub(r"\s*/\s*", "/", lines[0]) != re.sub(r"\s*/\s*", "/", wanted):
                fail(f"slide {number} header {sid} expected {wanted!r}, found {lines}")
    return report
