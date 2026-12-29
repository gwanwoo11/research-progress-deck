import sys
import unittest
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins/research-progress-deck/skills/research-progress-deck"
sys.path.insert(0, str(ROOT / "scripts"))

from korean_style import issues


class KoreanStyleTest(unittest.TestCase):
    def test_declarative_and_polite_endings(self):
        for text in ("두 그룹으로 나눈다", "오차가 줄었다.", "결과가 같다",
                     "측정 결과다", "평균은 2.5이다", "증가합니다.", "변화가 없습니다",
                     "다시 확인해요!", "차이가 있어요", "값을 확인하세요"):
            with self.subTest(text=text):
                self.assertEqual(issues(text), ["Korean sentence ending"])

    def test_predicate_nominalizations(self):
        for text in ("시편을 분류함", "재검사를 했음.", "두 군으로 구분됨",
                     "검토 필요함", "개선될 것임", "편차가 있음", "차이 없음",
                     "원인을 설명함", "분석을 완료하였음", "실험 예정임"):
            with self.subTest(text=text):
                self.assertEqual(issues(text), ["Korean predicate nominalization"])

    def test_research_annotations_and_punctuation(self):
        for text in ("정확도가 향상되었다 [1]", "정확도가 향상되었다 (n=40)",
                     "다음과 같이 분류한다:", "표본을 분류한다;", "향상되었다\u00a0[2]",
                     unicodedata.normalize("NFD", "정확도가 향상되었다.")):
            with self.subTest(text=text):
                self.assertEqual(issues(text), ["Korean sentence ending"])

    def test_common_nominalizations_without_matching_arbitrary_nouns(self):
        for text in ("표본을 분류함 [1]", "일치율이 높음", "필요한 단계임", "핵심 방법임",
                     "표본을 분류하기", unicodedata.normalize("NFD", "개선되었음")):
            with self.subTest(text=text):
                self.assertEqual(issues(text), ["Korean predicate nominalization"])

    def test_nouns_with_similar_endings(self):
        for text in ("회의 어젠다", "연구 아젠다", "분전함", "전자투표함", "투표함",
                     "대조군 포함 (n=3)", "신호 잡음", "초기 모임", "시편 크기", "분류기"):
            with self.subTest(text=text):
                self.assertEqual(issues(text), [])

    def test_domain_nouns_and_verbs_ending_in_ham(self):
        for text in ("연구 대상 잠수함", "원자력잠수함", "군함", "소속과 직함"):
            with self.subTest(text=text):
                self.assertEqual(issues(text), [])
        self.assertEqual(issues("전문가가 결과를 해석함"), ["Korean predicate nominalization"])

    def test_checks_earlier_sentences_and_reports_each_issue_once(self):
        self.assertEqual(issues("평균은 2.5이다. 차이가 났다. 추가 확인"),
                         ["Korean sentence ending"])
        self.assertCountEqual(issues("표본을 분류함。결과가 다릅니다.\n추가 실험"),
                              ["Korean predicate nominalization", "Korean sentence ending"])

    def test_hard_breaks_end_lines(self):
        for separator in ("\n", "\r\n", "\v"):
            with self.subTest(separator=separator):
                self.assertEqual(issues("실험이 끝났다" + separator + "시편 확인"),
                                 ["Korean sentence ending"])

    def test_lexical_nouns_and_numbers(self):
        for text in ("반복 실험", "표면 결함.", "미세결함", "노출 위험", "관리 책임",
                     "등록 확인", "대조군 포함", "미포함", "그룹 구분", "연구 개요", "명함",
                     "재검사 필요", "바다", "가나다", "캐나다", "노출 과다",
                     "고장 빈도 증가", "국외 연구 비교", "영상 프레임", "오차 0.05 ± 0.01", "3.14", ""):
            with self.subTest(text=text):
                self.assertEqual(issues(text), [])

    def test_internal_clauses_are_not_endings(self):
        self.assertEqual(issues("오차가 있음에도 기존보다 높은 일치율"), [])
        self.assertEqual(issues("기존보다 높은 수치가 확인된 시편 수"), [])
