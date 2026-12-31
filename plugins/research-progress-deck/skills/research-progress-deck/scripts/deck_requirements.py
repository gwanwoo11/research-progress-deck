"""Check a completed deck against the talk's separate review record."""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from typing import NamedTuple

from deck_agenda import AGENDA_TITLES, validate_agenda
from deck_interview import record_step
from deck_inventory import visible_text_shapes
from deck_package import A, P, paragraph_text, q
from korean_style import issues


class Line(NamedTuple):
    location: str
    text: str
    parent: str | None


def visible_copy(deck, slides):
    pages = {}
    for slide in slides:
        root = deck.xml(slide.part)
        if root.get("show") in {"0", "false"}:
            continue
        rows = pages[slide.number] = []
        tree = root.find(f"./{q(P, 'cSld')}/{q(P, 'spTree')}")
        for shape in visible_text_shapes(tree if tree is not None else (), include_tables=True):
            props = shape.find(f"./*/{q(P, 'cNvPr')}")
            name = props.get("name", "?") if props is not None else "?"
            parents = {}
            for index, p in enumerate(shape.iter(q(A, "p")), 1):
                text = paragraph_text(p).strip()
                if not text:
                    continue
                style = p.find(q(A, "pPr"))
                level = int(style.get("lvl", "0")) if style is not None else 0
                parents = {k: v for k, v in parents.items() if k < level}
                if shape.tag == q(P, "sp") and (style is None or style.find(q(A, "buNone")) is None):
                    parents[level] = text
                    parent = parents.get(level - 1)
                else:
                    parent = None
                rows.append(Line(f"{name}, paragraph {index}", text, parent))
    return pages


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def substantive(value):
    if not nonempty(value):
        return False
    text = normalized(value).casefold()
    if re.match(r"(pending|todo|tbd|placeholder|not yet reviewed)\b", text):
        return False
    words = "".join(c for c in text if c.isalnum())
    return len(words) > 1 and not words.endswith(("검토대기", "검토예정", "검토중", "미검토", "미확인")) and words not in {
        "na", "none", "todo", "tbd", "pending", "reviewpending", "notreviewed", "placeholder",
        "ok", "done", "verified", "retired", "withdrawn", "확인", "완료", "보류", "대기", "없음", "철회", "해당없음",
    }


def index_items(record, label):
    if not isinstance(record, dict) or not isinstance(record.get("korean_style"), bool):
        raise ValueError(f"{label}: set korean_style to true or false")
    items = record.get("requirements")
    if not isinstance(items, list) or not items:
        raise ValueError(f"{label}: expected a nonempty requirements list")
    indexed = {}
    for item in items:
        if not isinstance(item, dict) or not all(nonempty(item.get(k)) for k in ("id", "source", "requirement")):
            raise ValueError(f"{label}: each entry needs an id, source and requirement")
        key = item["id"].strip()
        if key in indexed:
            raise ValueError(f"{label}: duplicate id {key}")
        indexed[key] = item
        if item.get("status") == "retired":
            continue
        if item.get("evidence_type", "slide") not in ("slide", "off_slide", "agenda"):
            raise ValueError(f"{key}: evidence_type must be slide, off_slide or agenda")
        evidence = item.get("evidence", [])
        excluded = item.get("exclude", [])
        if not isinstance(evidence, list) or not isinstance(excluded, list) or not all(map(nonempty, excluded)):
            raise ValueError(f"{key}: expected a list of evidence and a list of nonempty excluded phrases")
        for entry in evidence:
            if (not isinstance(entry, dict) or type(entry.get("slide")) is not int
                    or not nonempty(entry.get("quote"))):
                raise ValueError(f"{key}: evidence needs an integer slide and a nonempty quote")
            if "parent" in entry and not nonempty(entry["parent"]):
                raise ValueError(f"{key}: parent must be a nonempty excerpt")
    return indexed


def hierarchy(item):
    return Counter((normalized(e["parent"]), normalized(e["quote"]))
                   for e in item.get("evidence", []) if "parent" in e)


def check_preserved(key, old, item, problems):
    retained = set(map(normalized, item.get("exclude", [])))
    for phrase in old.get("exclude", []):
        if normalized(phrase) not in retained:
            problems.append(f"{key}: previous exclusion removed: {phrase!r}")
    for parent, child in hierarchy(old) - hierarchy(item):
        problems.append(f"{key}: previous hierarchy check removed: {child!r} below {parent!r}")
    if old.get("evidence") and not item.get("evidence"):
        problems.append(f"{key}: previous slide evidence removed")
    if old.get("evidence_type") == "off_slide" and item.get("evidence_type") != "off_slide":
        problems.append(f"{key}: previous off_slide check removed")
    if old.get("evidence_type") == "agenda" and item.get("evidence_type") != "agenda":
        problems.append(f"{key}: previous agenda check removed")


def check_slides(key, evidence, excluded, pages, problems):
    if not evidence and not excluded:
        problems.append(f"{key}: missing slide evidence or exclusion")
    for entry in evidence:
        number, quote = entry["slide"], normalized(entry["quote"])
        lines = [line for line in pages.get(number, ()) if quote in line.text]
        if not lines:
            problems.append(f"{key}: slide {number} lacks visible text {quote!r}")
        if "parent" in entry:
            parent = normalized(entry["parent"])
            if not any(line.parent and parent in line.parent for line in lines):
                problems.append(f"{key}: slide {number} needs {quote!r} one level below {parent!r}")
    for phrase in map(normalized, excluded):
        for number, rows in pages.items():
            if any(phrase in line.text for line in rows):
                problems.append(f"{key}: slide {number} contains excluded text {phrase!r}")


def agenda_decisions(plan):
    sections = plan.get("sections")
    names = [s.get("name") for s in sections if isinstance(s, dict)] if isinstance(sections, list) else []
    return names, plan.get("limit", 5), plan.get("outside", [])


def review_agenda(deck, record, earlier, active, pages, problems):
    agenda_ids = [key for key, item in active.items() if item.get("evidence_type") == "agenda"]
    misplaced = [key for key, item in active.items() if item.get("evidence_type", "slide") == "slide"
                 and re.search(r"목차|\b(?:table of contents|agenda)\b",
                               re.sub(r"negotiation agenda", "", item["requirement"], flags=re.I), re.I)]
    contents = [number for number, lines in pages.items()
                if lines and lines[0].text.casefold() in AGENDA_TITLES]
    if "agenda" not in record and not (misplaced or agenda_ids or contents):
        return {}, misplaced
    start = len(problems)
    for key in misplaced:
        problems.append(f"{key}: agenda constraints belong to the dedicated agenda check")
    if len(agenda_ids) != 1:
        problems.append("requirements: give the agenda its own single evidence_type=agenda requirement")
    agenda = record.get("agenda")
    approved = isinstance(agenda, dict) and substantive(agenda.get("source"))
    prior = earlier.get("agenda")
    if isinstance(agenda, dict):
        if contents and agenda.get("slide") != contents[0]:
            problems.append(f"agenda: check the visible contents on slide {contents[0]}")
        if isinstance(prior, dict) and agenda_decisions(agenda) != agenda_decisions(prior):
            reason = agenda.get("change_source")
            if not substantive(reason) or normalized(reason) == normalized(str(prior.get("change_source", ""))):
                problems.append("agenda: changed headings, limit or exclusions need a fresh change_source")
    report = validate_agenda(deck, agenda, problems, approved)
    report["structure_matches"] = len(problems) == start
    return report, misplaced


def check_record(deck, record, pages, fingerprint, problems, previous):
    items = index_items(record, "requirements")
    if "brief" in record:
        step = record_step(record)
        if step["action"] != "ready":
            missing = ", ".join(step["fields"]) if "fields" in step else f"round {step['round']} pending"
            problems.append(f"brief: {step['action']} before delivery ({missing})")
    if record.get("reviewed_sha256") != fingerprint:
        problems.append("requirements: final review missing or for a different PPTX")
    prior = {}
    earlier = {}
    if previous is not None:
        earlier = json.loads(previous.read_text(encoding="utf-8-sig"))
        prior = index_items(earlier, "previous requirements")
        if "brief" in earlier and "brief" not in record:
            problems.append("requirements: previous brief removed")
        if "agenda" in earlier and "agenda" not in record:
            problems.append("requirements: previous agenda removed")
        if earlier["korean_style"] and not record["korean_style"]:
            problems.append("requirements: previous korean_style check disabled")
        for key in sorted(prior.keys() - items.keys()):
            problems.append(f"{key}: previous requirement removed, keep the original ID and text")
    pages = {
        number: [Line(line.location, normalized(line.text), normalized(line.parent) if line.parent else None)
                 for line in rows]
        for number, rows in pages.items()
    }
    active = {key: item for key, item in items.items() if item.get("status") != "retired"}
    agenda = record.get("agenda")
    agenda_report, misplaced = review_agenda(deck, record, earlier, active, pages, problems)
    checked = []
    off_slide = []
    retired = []
    for key, item in items.items():
        before = len(problems)
        old = prior.get(key)
        if old and old["requirement"] != item["requirement"]:
            problems.append(f"{key}: previous requirement rewritten, keep the original ID and text")
        if not substantive(item.get("review")):
            problems.append(f"{key}: missing review or substantive reason for retirement")
        if item.get("status") == "retired":
            if not substantive(item.get("change_source")):
                problems.append(f"{key}: retirement needs a change_source identifying the instruction")
            if old and old.get("status") != "retired":
                retired.append(key)
            continue
        if item.get("status") != "verified":
            problems.append(f"{key}: requirement has not been verified")
        if old and old.get("status") != "retired":
            check_preserved(key, old, item, problems)
        evidence = item.get("evidence", [])
        excluded = item.get("exclude", [])
        if item.get("evidence_type") == "agenda":
            if excluded or any(not isinstance(agenda, dict) or e["slide"] != agenda.get("slide")
                               or normalized(e["quote"]) not in agenda_report.get("entries", [])
                               or "parent" in e for e in evidence):
                problems.append(f"{key}: agenda quotes must be actual visible entries on the agenda slide")
            if len(problems) == before and agenda_report.get("structure_matches"):
                checked.append(key)
        elif item.get("evidence_type") == "off_slide":
            if evidence or excluded:
                problems.append(f"{key}: off_slide review cannot include slide evidence or exclusions")
            if len(problems) == before:
                off_slide.append(key)
        else:
            check_slides(key, evidence, excluded, pages, problems)
            if len(problems) == before and key not in misplaced:
                checked.append(key)
    if all(item.get("status") == "retired" for item in items.values()):
        problems.append("requirements: no active requirements")
    return {
        "agenda": agenda_report,
        "matched_requirements": checked,
        "off_slide_requirements": off_slide,
        "newly_retired_requirements": retired,
        "previous_requirements": "checked" if previous is not None else "not checked",
    }


def review(deck, slides, scope, record, korean_style, problems, previous):
    pages = visible_copy(deck, slides)
    report = {}
    exceptions = set()
    if record is not None:
        stream = deck.zip.fp
        stream.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        report["pptx_sha256"] = digest.hexdigest()
        report.update(check_record(deck, record, pages, digest.hexdigest(), problems, previous))
        korean_style = korean_style or record["korean_style"]
        if not isinstance(record.get("verbatim", []), list):
            raise ValueError("verbatim: expected a list")
        for exception in record.get("verbatim", []):
            if (not isinstance(exception, dict) or type(exception.get("slide")) is not int
                    or not all(nonempty(exception.get(k)) for k in ("text", "source"))):
                raise ValueError("verbatim: expected slide, exact text and source")
            exceptions.add((exception["slide"], exception["text"]))
    if korean_style:
        report["style_slides"] = sorted(scope.intersection(pages))
        report["verbatim_matches"] = []
        for number in report["style_slides"]:
            for location, text, _ in pages[number]:
                if (number, text) in exceptions:
                    report["verbatim_matches"].append({"slide": number, "location": location, "text": text})
                    continue
                for issue in issues(text):
                    problems.append(f"slide {number}, {location}: {issue}: {text}")
    return report
