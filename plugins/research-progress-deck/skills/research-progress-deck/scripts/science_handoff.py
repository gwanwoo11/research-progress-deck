"""Resolve claims from a local evidence map to a PowerPoint deck."""
import argparse
import filecmp
import json
import re
import hashlib
import sys
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from deck_package import Deck

SLIDE_ID = re.compile(r"^slide-id:(\d+)(?=\s|\||$)", re.IGNORECASE)


def read_evidence_map(path):
    """Read a deck evidence map and compare any recorded source checksums."""
    with path.open(encoding="utf-8-sig") as stream:
        report = json.load(stream)
    if not isinstance(report, dict) or report.get("version") != 1:
        raise ValueError("expected an evidence map with version 1")
    sources, claims = report.get("sources"), report.get("claims")
    if not isinstance(sources, dict) or not isinstance(claims, dict):
        raise ValueError("sources and claims must be objects keyed by ID")
    paths, checks = {}, {}
    for key, source in sources.items():
        entry = {"path": source} if isinstance(source, str) else source
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not entry["path"].strip():
            raise ValueError(f"source {key} needs a file path")
        paths[key] = entry["path"]
        expected = entry.get("sha256")
        file = path.parent / entry["path"]
        if expected is not None and (not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected)):
            raise ValueError(f"invalid SHA-256 for source {key}")
        if not file.is_file():
            checks[key] = "source file missing"
        elif expected:
            digest = hashlib.sha256()
            with file.open("rb") as inp:
                for chunk in iter(lambda: inp.read(1024 * 1024), b""):
                    digest.update(chunk)
            checks[key] = "current" if digest.hexdigest() == expected.lower() else "source file changed"
        else:
            checks[key] = "no reference checksum"
    report["sources"] = paths
    report.setdefault("question", "")
    report.setdefault("decisions", [])
    for key, item in claims.items():
        if not isinstance(item, dict) or not isinstance(item.get("statement"), str):
            raise ValueError(f"claim {key} needs a statement")
        evidence, uses = item.get("evidence", []), item.get("uses", [])
        if not isinstance(evidence, list) or not isinstance(uses, list):
            raise ValueError(f"claim {key} needs evidence and uses lists")
        changed, issues = [], []
        verified = bool(evidence)
        for ref in evidence:
            if not isinstance(ref, dict) or not isinstance(ref.get("source"), str) or ref["source"] not in paths:
                raise ValueError(f"unknown evidence source for claim {key}")
            source = ref["source"]
            if checks[source] != "current":
                verified = False
                issues.append(f"{source}: {checks[source]}")
                if checks[source] != "no reference checksum":
                    changed.append(source)
        for use in uses:
            if not isinstance(use, dict) or not all(isinstance(use.get(k), str) for k in ("path", "locator")):
                raise ValueError(f"claim {key} has an invalid slide location")
        item.update(evidence=evidence, uses=uses, changed_sources=sorted(set(changed)),
                    status="changed" if changed else ("current" if verified else "unverified"),
                    changed_targets=[], definition_changed=None, issues=list(dict.fromkeys(issues)))
    return report


def deck_claims(project, deck_path, report, registered_deck=None):
    current_path = deck_path.resolve(strict=True)
    linked_path = (registered_deck or deck_path).resolve()
    deck_version_changed = current_path != linked_path and (
        not linked_path.is_file() or not filecmp.cmp(current_path, linked_path, shallow=False)
    )
    with Deck(current_path) as deck:
        numbers = {slide.id: slide.number for slide in deck.slides()}
    linked, candidates = [], []
    for claim_id, item in report["claims"].items():
        uses = []
        for use in item["uses"]:
            if (project.parent / use["path"]).resolve() != linked_path:
                continue
            match = SLIDE_ID.match(use["locator"].strip())
            slide_id = match[1] if match else None
            uses.append({**use, "slide_id": slide_id, "slide_number": numbers.get(slide_id)})
        claim = {
            "id": claim_id,
            "statement": item["statement"],
            "status": item["status"],
            "changed_sources": item["changed_sources"],
            "changed_targets": item["changed_targets"],
            "definition_changed": item["definition_changed"],
            "issues": item["issues"],
            "evidence": [
                {**source, "path": report["sources"][source["source"]]}
                for source in item["evidence"]
            ],
        }
        if not uses:
            candidates.append(claim)
            continue
        linked.append({
            **claim,
            "needs_review": (
                deck_version_changed or item["status"] != "current"
                or any(use["slide_number"] is None for use in uses)
            ),
            "slides": uses,
        })
    return {
        "project": str(project),
        "deck": str(current_path),
        "registered_deck": str(linked_path),
        "deck_version_changed": deck_version_changed,
        "question": report["question"],
        "decisions": report["decisions"],
        "linked_claims": linked,
        "unlinked_claims": candidates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="local evidence-map JSON")
    parser.add_argument("deck", type=Path, help="PPTX whose current slide numbers to inspect")
    parser.add_argument("--registered-deck", type=Path,
                        help="earlier deck path registered in the project, if inspecting a new version")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        project = args.project.resolve(strict=True)
        report = read_evidence_map(project)
        result = deck_claims(project, args.deck, report, args.registered_deck)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, ParseError) as error:
        parser.exit(2, f"Evidence map: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
