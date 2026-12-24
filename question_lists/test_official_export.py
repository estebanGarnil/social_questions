import json
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import User

from .models import Question, QuestionList


class OfficialListExportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="audit-test@example.com",
            password="test-password-2026",
            display_name="Audit test user",
        )
        cls.official = QuestionList.objects.create(
            owner=cls.user,
            is_official=True,
            official_slug="quiz",
            name="Questions cons",
            description="Réponds avant la fin du chrono.",
            visibility=QuestionList.Visibility.PUBLIC,
            show_on_home=True,
            display_order=1,
            color=QuestionList.Color.PURPLE,
            icon=QuestionList.Icon.BRAIN,
            default_time_limit_seconds=5,
        )
        cls.hidden = QuestionList.objects.create(
            is_official=True,
            official_slug="hidden",
            name="Liste masquée",
            show_on_home=False,
            is_active=False,
            display_order=2,
        )
        cls.personal = QuestionList.objects.create(
            owner=cls.user,
            name="Liste personnelle",
            visibility=QuestionList.Visibility.PUBLIC,
        )
        cls.quiz = Question.objects.create(
            question_list=cls.official,
            author=cls.user,
            text="Quelle est la capitale de la France ?",
            answer="Paris",
            has_timer=True,
            position=1,
        )
        cls.choice = Question.objects.create(
            question_list=cls.official,
            text="Thé ou café ?",
            choices=["Thé", "Café"],
            has_timer=True,
            time_limit_seconds=15,
            position=0,
        )
        cls.inactive = Question.objects.create(
            question_list=cls.official,
            text="Ancienne question",
            is_active=False,
            position=2,
        )
        Question.objects.create(
            question_list=cls.personal,
            text="Question personnelle à exclure",
        )

    def export(self, **options):
        stdout = StringIO()
        call_command(
            "export_official_lists",
            stdout=stdout,
            no_color=True,
            **options,
        )
        return json.loads(stdout.getvalue())

    def test_only_official_lists_including_hidden_lists(self):
        payload = self.export()

        self.assertEqual(payload["format"], "dancefloor.official-list-audit")
        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["list_count"], 2)
        self.assertEqual(payload["question_count"], 3)
        self.assertEqual(
            [item["slug"] for item in payload["lists"]],
            ["quiz", "hidden"],
        )
        self.assertFalse(payload["lists"][1]["show_on_home"])
        self.assertFalse(payload["lists"][1]["is_active"])

    def test_cards_preserve_ids_content_and_effective_timers(self):
        item = self.export(slug="quiz")["lists"][0]
        self.assertEqual(item["id"], str(self.official.id))
        self.assertEqual(item["question_count"], 3)
        self.assertEqual(item["active_question_count"], 2)
        self.assertEqual(item["default_time_limit_seconds"], 5)

        choice, quiz, inactive = item["questions"]
        self.assertEqual(choice["id"], str(self.choice.id))
        self.assertEqual(choice["choices"], ["Thé", "Café"])
        self.assertEqual(choice["time_limit_seconds"], 15)
        self.assertEqual(choice["effective_time_limit_seconds"], 15)
        self.assertEqual(quiz["id"], str(self.quiz.id))
        self.assertEqual(quiz["answer"], "Paris")
        self.assertTrue(quiz["has_timer"])
        self.assertIsNone(quiz["time_limit_seconds"])
        self.assertEqual(quiz["effective_time_limit_seconds"], 5)
        self.assertFalse(inactive["is_active"])
        self.assertFalse(inactive["has_timer"])
        self.assertIsNone(inactive["effective_time_limit_seconds"])

    def test_export_excludes_personal_attribution(self):
        payload = self.export()
        serialized = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn(str(self.user.id), serialized)
        self.assertNotIn(self.user.email, serialized)
        self.assertNotIn(self.user.display_name, serialized)
        self.assertNotIn("Question personnelle à exclure", serialized)

        for item in payload["lists"]:
            self.assertNotIn("owner", item)
            self.assertNotIn("owner_id", item)
            for question in item["questions"]:
                self.assertNotIn("author", question)
                self.assertNotIn("author_id", question)

    def test_invalid_slug_fails(self):
        with self.assertRaises(CommandError):
            self.export(slug="missing")

    def test_export_does_not_change_records(self):
        lists_before = list(
            QuestionList.objects.order_by("id").values()
        )
        questions_before = list(
            Question.objects.order_by("id").values()
        )
        self.export()

        self.assertEqual(
            list(QuestionList.objects.order_by("id").values()),
            lists_before,
        )
        self.assertEqual(
            list(Question.objects.order_by("id").values()),
            questions_before,
        )

    def test_empty_export(self):
        QuestionList.objects.filter(is_official=True).delete()
        payload = self.export()

        self.assertEqual(payload["lists"], [])
        self.assertEqual(payload["list_count"], 0)
        self.assertEqual(payload["question_count"], 0)
