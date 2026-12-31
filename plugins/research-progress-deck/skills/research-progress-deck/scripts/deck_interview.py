"""Read the talk's brief and return the next decision for the host to ask about."""
import argparse
import json
from pathlib import Path
import re
import sys


STAGES = (("topic",), ("audience", "purpose"), ("focus", "scope"), ("story", "evidence"))
MAX_ROUNDS = 5


def answered(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "", "-", "?", "tbd", "todo", "unknown", "pending", "미정", "미확인", "대기",
    }


def next_step(brief):
    """Plan one exchange. Only the host can assess the content of an actual reply."""
    if not isinstance(brief, dict):
        raise ValueError("Add a brief object to the requirements record before planning")
    rounds = brief.get("rounds", [])
    if not isinstance(rounds, list) or len(rounds) > MAX_ROUNDS:
        raise ValueError("brief.rounds must contain at most five question and answer pairs")
    for number, item in enumerate(rounds, 1):
        if not isinstance(item, dict) or not answered(item.get("question")):
            raise ValueError(f"brief round {number} needs the question asked")
        if not answered(item.get("answer")):
            if number != len(rounds):
                raise ValueError(f"brief round {number} still awaits a reply")
            return {"action": "wait", "round": number, "question": item["question"]}

    groups = [[key for key in stage if not answered(brief.get(key))] for stage in STAGES]
    groups = [fields for fields in groups if fields]
    if "research_choice" in brief and not answered(brief["research_choice"]):
        groups.append(["research_choice"])
    if "outline_approved" in brief and brief["outline_approved"] is not True:
        groups.append(["outline_approved"])
    if not groups:
        return {"action": "ready", "answered_rounds": len(rounds)}
    remaining = MAX_ROUNDS - len(rounds)
    if not remaining:
        return {"action": "blocked", "fields": [key for group in groups for key in group]}

    # Keep the topic separate while possible. Reserve a final exchange for outline review.
    if len(groups) > remaining and remaining > 1 and groups[0] == ["topic"]:
        groups = groups[:1]
    count = max(1, len(groups) - remaining + 1)
    return {"action": "ask", "round": len(rounds) + 1,
            "fields": [key for group in groups[:count] for key in group]}


def record_step(record):
    """Honor pending outline approvals recorded before the dedicated brief field."""
    brief = record.get("brief")
    if isinstance(brief, dict) and "outline_approved" not in brief:
        for item in record.get("requirements", []):
            if not isinstance(item, dict) or item.get("status") != "pending":
                continue
            request = str(item.get("requirement", ""))
            if (re.search(r"목차|구성안|대표 슬라이드|outline|sample slide", request, re.I)
                    and re.search(r"승인\s*후\s*제작|approval before (?:production|drafting)", request, re.I)):
                brief = dict(brief, outline_approved=False)
                break
    return next_step(brief)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.requirements.read_text(encoding="utf-8-sig"))
        if not isinstance(record, dict):
            raise ValueError("expected a requirements object")
        step = record_step(record)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(step, ensure_ascii=False, indent=2))
    return 0 if step["action"] == "ready" else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
