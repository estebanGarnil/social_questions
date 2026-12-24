import json
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Question, QuestionList
from .order_cards import split_order_card


PROMPT = "Classe les éléments."
TEXT = PROMPT + "\nA. Alpha • B. Bravo • C. Charlie • D. Delta"
ANSWER = "B. Bravo → D. Delta → A. Alpha → C. Charlie\nExplication."


class OrderCardConversionTests(TestCase):
    def setUp(self):
        self.item = QuestionList.objects.create(
            name="Dans le bon ordre", official_slug="dans-le-bon-ordre",
            is_official=True, visibility=QuestionList.Visibility.PUBLIC,
        )
        self.card = Question.objects.create(
            question_list=self.item, text=TEXT, answer=ANSWER,
            has_timer=True, time_limit_seconds=20, position=5,
        )
        self.disabled = Question.objects.create(
            question_list=self.item, text="Ancienne question", is_active=False,
        )

    def run_conversion(self, *args, count=1):
        output = StringIO()
        call_command("convert_order_cards", *args, expected_count=count, stdout=output)
        return json.loads(output.getvalue())

    def test_preview_apply_and_repeat(self):
        result = self.run_conversion()
        self.assertEqual(result["converted"], 1)
        self.card.refresh_from_db()
        self.assertEqual(self.card.text, TEXT)
        self.assertEqual(self.card.choices, [])
        self.run_conversion("--apply")
        self.card.refresh_from_db()
        self.assertEqual(self.card.text, PROMPT)
        self.assertEqual(self.card.choices, ["Alpha", "Bravo", "Charlie", "Delta"])
        self.assertEqual(self.card.answer, ANSWER)
        self.assertEqual(self.card.position, 5)
        self.assertEqual(self.card.time_limit_seconds, 20)
        self.assertTrue(self.card.has_timer)
        self.assertEqual(self.item.questions.count(), 2)
        self.disabled.refresh_from_db()
        self.assertFalse(self.disabled.is_active)
        self.assertEqual(self.disabled.text, "Ancienne question")
        result = self.run_conversion("--apply")
        self.assertEqual(result["already_converted"], 1)
        self.assertEqual(result["converted"], 0)

    def test_bad_card_rolls_back(self):
        Question.objects.create(
            question_list=self.item, text="Invalid", answer="Invalid", position=6,
        )
        with self.assertRaises(CommandError):
            self.run_conversion("--apply", count=2)
        self.card.refresh_from_db()
        self.assertEqual(self.card.text, TEXT)
        self.assertEqual(self.card.choices, [])

    def test_wrong_count(self):
        with self.assertRaises(CommandError):
            self.run_conversion("--apply", count=290)

    def test_bad_answer(self):
        with self.assertRaises(ValueError):
            split_order_card(TEXT, ANSWER.replace("Bravo", "Wrong"))
        with self.assertRaises(ValueError):
            split_order_card(TEXT, "A. Alpha → A. Alpha → C. Charlie → D. Delta")
