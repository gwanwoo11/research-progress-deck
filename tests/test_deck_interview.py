import json
import sys
import unittest

from test_deck_workflow import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from deck_interview import next_step


DECISIONS = dict(topic="Catalogue accuracy", audience="New lab staff", purpose="Teach matching",
                 focus="First entry errors", scope="Two workflows, one batch",
                 story="Follow one specimen", evidence="Compare against the register")


class InterviewTest(unittest.TestCase):
    def setUp(self):
        example = ROOT / "assets" / "requirements.example.json"
        self.brief = json.loads(example.read_text(encoding="utf-8"))["brief"]
        self.brief["topic"] = DECISIONS["topic"]

    def reply(self, fields, **choices):
        rounds = self.brief["rounds"]
        n = len(rounds) + 1
        self.assertEqual(next_step(self.brief), dict(action="ask", round=n, fields=fields))
        rounds.append(dict(question="Decide " + ", ".join(fields)))
        self.assertEqual(next_step(self.brief)["action"], "wait")
        rounds[-1]["answer"] = ", ".join(map(str, choices.values()))
        self.brief.update(choices)

    def answer_core_questions(self):
        self.reply(["audience", "purpose"], audience="New staff", purpose="Compare entry methods")
        self.brief = json.loads(json.dumps(self.brief))
        self.reply(["focus", "scope"], focus="ID errors", scope="Only one batch", story="Trace an ID")
        self.reply(["evidence"], evidence="First entry versus register")

    def test_an_explicit_preproduction_approval_survives_an_older_brief(self):
        from deck_interview import record_step
        item = dict(requirement="목차 및 대표 슬라이드 승인 후 제작", status="pending")
        record = dict(brief=dict(DECISIONS), requirements=[item])
        self.assertEqual(record_step(record)["fields"], ["outline_approved"])
        self.assertNotIn("outline_approved", record["brief"])
        record["brief"]["outline_approved"] = True
        self.assertEqual(record_step(record)["action"], "ready")
        del record["brief"]["outline_approved"]
        item["status"] = "retired"
        self.assertEqual(record_step(record)["action"], "ready")

    def test_three_adaptive_rounds_and_no_repeat_after_resume(self):
        self.answer_core_questions()
        self.assertEqual(next_step(self.brief), dict(action="ready", answered_rounds=3))

    def test_four_or_five_rounds_with_research_choice_and_outline(self):
        self.brief["research_choice"] = ""
        self.answer_core_questions()
        self.reply(["research_choice"], research_choice="Prefer the paired study")
        self.assertEqual(next_step(self.brief), dict(action="ready", answered_rounds=4))
        self.brief["outline_approved"] = False
        self.reply(["outline_approved"], outline_approved=True)
        self.assertEqual(next_step(self.brief), dict(action="ready", answered_rounds=5))
        self.brief["scope"] = ""
        self.assertEqual(next_step(self.brief), dict(action="blocked", fields=["scope"]))

    def test_known_answers_and_single_gap(self):
        self.brief.update(DECISIONS)
        self.assertEqual(next_step(self.brief), dict(action="ready", answered_rounds=0))
        self.brief["audience"] = "TBD"
        self.reply(["audience"], audience="Returning reviewers")
        self.assertEqual(next_step(self.brief), dict(action="ready", answered_rounds=1))

    def test_topic_first_and_space_for_final_decision(self):
        self.brief.update(topic="", research_choice="", outline_approved=False)
        self.reply(["topic"], topic="Catalogue accuracy")
        self.reply(["audience", "purpose", "focus", "scope"], audience="Staff", purpose="Train",
                   focus="First entry errors", scope="One batch")
        self.reply(["story", "evidence"], story="Walkthrough", evidence="Register")
        self.reply(["research_choice"], research_choice="Compare both studies")
        self.assertEqual(next_step(self.brief)["fields"], ["outline_approved"])

    def test_unanswered_round_blocks_even_a_filled_in_brief(self):
        self.brief.update(DECISIONS)
        self.brief["rounds"] = [dict(question="Choose the comparison", answer="")]
        self.assertEqual(next_step(self.brief)["action"], "wait")
        self.brief["rounds"].append(dict(question="What else?"))
        with self.assertRaisesRegex(ValueError, "awaits a reply"):
            next_step(self.brief)

    def test_invalid_entries_and_over_budget(self):
        for invalid in (None, {"rounds": "ready"}, {"rounds": [{}]},
                        {"rounds": [dict(question="Which comparison?", answer="Both")] * 6}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                next_step(invalid)
