import json

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User

from .models import Question, QuestionList
from .official_import import import_official_list, parse_official_list


class EnrichedCardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(
            email="cards@example.com",
            password="test-password-2026",
            display_name="Cards",
        )
        cls.other = User.objects.create_user(
            email="other@example.com",
            password="test-password-2026",
            display_name="Other",
        )
        cls.question_list = QuestionList.objects.create(
            owner=cls.owner,
            name="Quiz",
            visibility="public",
        )

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.owner)
        self.collection = reverse(
            "question-collection", kwargs={"list_id": self.question_list.pk}
        )
        self.game = reverse("list-game", kwargs={"list_id": self.question_list.pk})

    def test_existing_question_is_unchanged(self):
        question = Question.objects.create(
            question_list=self.question_list, author=self.owner, text="Simple"
        )
        self.assertEqual(question.answer, "")
        self.assertFalse(question.has_timer)
        self.assertIsNone(question.time_limit_seconds)
        self.assertIsNone(question.effective_time_limit_seconds)

    def test_default_and_custom_timer(self):
        response = self.api.post(
            self.collection, {"text": "Question", "answer": "Réponse", "has_timer": True},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["answer"], "Réponse")
        self.assertEqual(response.data["effective_time_limit_seconds"], 10)
        self.assertIsNone(response.data["time_limit_seconds"])

        custom = self.api.post(
            self.collection, {"text": "Chrono", "time_limit_seconds": 25}, format="json"
        )
        self.assertEqual(custom.status_code, 201, custom.data)
        self.assertTrue(custom.data["has_timer"])
        self.assertEqual(custom.data["effective_time_limit_seconds"], 25)

        detail = reverse("question-detail", kwargs={
            "list_id": self.question_list.pk, "question_id": custom.data["id"]
        })
        disabled = self.api.patch(detail, {"has_timer": False}, format="json")
        self.assertEqual(disabled.status_code, 200, disabled.data)
        self.assertIsNone(disabled.data["time_limit_seconds"])
        self.assertIsNone(disabled.data["effective_time_limit_seconds"])

    def test_update_default_and_public_play(self):
        inherited = Question.objects.create(
            question_list=self.question_list, author=self.owner,
            text="Héritée", answer="Réponse", has_timer=True,
        )
        explicit = Question.objects.create(
            question_list=self.question_list, author=self.owner,
            text="Personnalisée", has_timer=True, time_limit_seconds=8,
        )
        url = reverse("question-list-detail", kwargs={"pk": self.question_list.pk})
        update = self.api.patch(url, {"default_time_limit_seconds": 20}, format="json")
        self.assertEqual(update.status_code, 200, update.data)
        self.api.force_authenticate(user=None)
        response = self.api.get(self.game)
        self.assertEqual(response.status_code, 200, response.data)
        cards = {item["id"]: item for item in response.data["questions"]}
        self.assertEqual(cards[str(inherited.pk)]["answer"], "Réponse")
        self.assertEqual(cards[str(inherited.pk)]["effective_time_limit_seconds"], 20)
        self.assertEqual(cards[str(explicit.pk)]["effective_time_limit_seconds"], 8)

    def test_invalid_timer(self):
        for payload in [
            {"text": "Test", "has_timer": True, "time_limit_seconds": 0},
            {"text": "Test", "has_timer": True, "time_limit_seconds": 3601},
            {"text": "Test", "has_timer": False, "time_limit_seconds": 10},
        ]:
            with self.subTest(payload=payload):
                response = self.api.post(self.collection, payload, format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(self.question_list.questions.count(), 0)

    def test_other_user_cannot_create(self):
        self.api.force_authenticate(self.other)
        response = self.api.post(
            self.collection, {"text": "Test", "has_timer": True}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def upload(self, payload):
        return SimpleUploadedFile(
            "quiz.json", json.dumps(payload).encode("utf-8"),
            content_type="application/json",
        )

    def test_mixed_official_import_and_reimport(self):
        payload = {
            "slug": "enriched-test",
            "name": "Quiz officiel",
            "default_time_limit_seconds": 15,
            "questions": [
                "Simple",
                {"text": "Réponse seule", "answer": "Oui"},
                {"text": "Chrono seul", "has_timer": True},
                {"text": "Combinée", "answer": "Non", "time_limit_seconds": 5},
            ],
        }
        result = import_official_list(
            data=parse_official_list(self.upload(payload)), user=self.owner
        )
        self.assertEqual(result.questions_created, 4)
        by_text = {q.text: q for q in result.question_list.questions.all()}
        self.assertIsNone(by_text["Simple"].effective_time_limit_seconds)
        self.assertEqual(by_text["Réponse seule"].answer, "Oui")
        self.assertEqual(by_text["Chrono seul"].effective_time_limit_seconds, 15)
        self.assertEqual(by_text["Combinée"].effective_time_limit_seconds, 5)
        again = import_official_list(
            data=parse_official_list(self.upload(payload)), user=self.owner
        )
        self.assertEqual(again.questions_created, 0)
        self.assertEqual(again.questions_skipped, 4)

    def test_invalid_import(self):
        for card in [
            {"text": "Test", "has_timer": True, "time_limit_seconds": True},
            {"text": "Test", "has_timer": False, "time_limit_seconds": 10},
            {"text": "Test", "answer": 123},
        ]:
            with self.subTest(card=card):
                payload = {"slug": "invalid", "name": "Invalid", "questions": [card]}
                with self.assertRaises(ValidationError):
                    parse_official_list(self.upload(payload))
