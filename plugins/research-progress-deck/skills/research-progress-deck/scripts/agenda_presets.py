"""Print default top-level agenda headings as a JSON list."""
import argparse
import json
import sys


_HEADINGS = {
    "kickoff": {
        "ko": ("개요", "연구 상세 내용", "추진 일정 및 향후 계획"),
        "en": ("Overview", "Research Details", "Timeline and Next Steps"),
    },
    "research_plan": {
        "ko": ("연구 배경 및 목적", "연구 내용 및 방법", "연구 추진계획"),
        "en": ("Background and Objectives", "Research Scope and Methods", "Implementation Plan"),
    },
    "interim": {
        "ko": ("연구 개요", "연구 수행 내용", "주요 연구 결과", "향후 계획"),
        "en": ("Research Overview", "Work Completed", "Key Findings", "Next Steps"),
    },
    "final": {
        "ko": ("연구 개요", "연구 수행 내용", "연구 결과", "결론 및 활용 방안"),
        "en": ("Research Overview", "Work Completed", "Results", "Conclusions and Applications"),
    },
    "academic": {
        "ko": ("서론", "연구 방법", "연구 결과", "고찰", "결론"),
        "en": ("Introduction", "Methods", "Results", "Discussion", "Conclusion"),
    },
    "progress": {
        "ko": ("연구 개요", "연구 진행 현황", "주요 결과", "향후 계획"),
        "en": ("Research Overview", "Progress to Date", "Key Results", "Next Steps"),
    },
    "literature": {
        "ko": ("조사 배경 및 목적", "조사 내용", "비교 및 분석", "결론"),
        "en": ("Background and Objectives", "Literature Review", "Comparison and Analysis", "Conclusion"),
    },
}


def default_headings(kind: str, language: str) -> list[str]:
    """Return a fresh list so each deck can customize its own agenda."""
    if kind not in _HEADINGS:
        raise ValueError(f"Unknown agenda kind: {kind!r}")
    if language not in _HEADINGS[kind]:
        raise ValueError(f"Unknown agenda language: {language!r}")
    return list(_HEADINGS[kind][language])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind")
    parser.add_argument("language")
    args = parser.parse_args()
    try:
        headings = default_headings(args.kind, args.language)
    except ValueError as error:
        parser.error(str(error))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(headings, ensure_ascii=False))
