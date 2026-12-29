"""Flag common Korean predicate endings in one visible slide paragraph."""

import re
import unicodedata

# Only a Hangul run can end a sentence here, so decimal points stay harmless.
_FINAL_WORD = re.compile(r"""(?<![가-힣])[가-힣]+(?=[”’"')\]]*[ \t\u00a0\u202f\u3000]*(?:[.!?:;。！？：；…(\[（［\r\n\v]|\Z))""")
_POLITE = ("해요", "돼요", "아요", "어요", "예요", "에요", "세요", "네요", "군요",
           "죠", "까요", "나요", "니까", "십시오")
_NOMINAL = ("됨", "했음", "됐음", "였음", "았음", "었음", "있음", "없음",
            "것임", "중임", "예정임", "계획임", "결과임", "원인임", "대상임",
            "단계임", "방법임", "높음", "분류하기")
# Allow compounds like 미세결함, but keep 과다 and 명함 exact for 결과다 and 설명함.
_NOUNS = {"가나다", "캐나다", "과다", "람다", "명함", "어젠다", "아젠다", "군함", "직함"}
_NOUN_SUFFIXES = ("바다", "결함", "포함", "보관함", "수거함", "우편함", "분전함", "투표함", "잠수함")


def issues(text: str) -> list[str]:
    """Return each detected kind of issue once, in order of appearance."""
    findings = {}
    for word in _FINAL_WORD.findall(unicodedata.normalize("NFC", text).strip()):
        if word in _NOUNS or word.endswith(_NOUN_SUFFIXES):
            continue
        if word.endswith(_POLITE) or (len(word) > 1 and word.endswith("다")):
            findings["Korean sentence ending"] = None
        elif word.endswith(_NOMINAL) or (len(word) > 1 and word.endswith("함")):
            findings["Korean predicate nominalization"] = None
    return list(findings)
