import json

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User

from .models import Question, QuestionList
from .official_import import import_official_list, parse_official_list


class ChoiceCardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            email="choices@example.test", password="Example-password-2026", display_name="Choices",
        )
        cls.other = User.objects.create_user(
            email="other-choices@example.test", password="Example-password-2026", display_name="Other",
        )
        cls.question_list = QuestionList.objects.create(
            owner=cls.user, name="Choices", visibility=QuestionList.Visibility.PUBLIC,
        )

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.collection = reverse("question-collection", kwargs={"list_id": self.question_list.pk})
        self.game = reverse("list-game", kwargs={"list_id": self.question_list.pk})

    def detail(self, card_id):
        return reverse("question-detail", kwargs={"list_id": self.question_list.pk, "question_id": card_id})

    def test_existing_card_and_guest_play(self):
        old = Question.objects.create(question_list=self.question_list, author=self.user, text="Simple")
        self.assertEqual(old.choices, [])
        result = self.api.post(self.collection, {
            "text": "Question", "choices": [" Oui ", "Non"], "answer": "Oui", "has_timer": True,
        }, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(result.data["choices"], ["Oui", "Non"])
        anonymous = APIClient()
        result = anonymous.get(self.game)
        self.assertEqual(result.status_code, 200, result.data)
        cards = {card["text"]: card for card in result.data["questions"]}
        self.assertEqual(cards["Simple"]["choices"], [])
        self.assertEqual(cards["Question"]["choices"], ["Oui", "Non"])
        self.assertEqual(cards["Question"]["answer"], "Oui")
        self.assertEqual(cards["Question"]["effective_time_limit_seconds"], 10)

    def test_multipart_create_and_update(self):
        result = self.api.post(self.collection, {
            "text": "Question", "choices": json.dumps(["Avant", "Après"]),
            "answer": "", "has_timer": "false", "time_limit_seconds": "",
        }, format="multipart")
        self.assertEqual(result.status_code, 201, result.data)
        card_id = result.data["id"]
        self.assertEqual(result.data["choices"], ["Avant", "Après"])
        unchanged = self.api.patch(self.detail(card_id), {"text": "New text"}, format="json")
        self.assertEqual(unchanged.status_code, 200, unchanged.data)
        self.assertEqual(unchanged.data["choices"], ["Avant", "Après"])
        updated = self.api.patch(self.detail(card_id), {
            "choices": json.dumps(["A", "B"]),
        }, format="multipart")
        self.assertEqual(updated.status_code, 200, updated.data)
        self.assertEqual(updated.data["choices"], ["A", "B"])
        cleared = self.api.patch(self.detail(card_id), {"choices": []}, format="json")
        self.assertEqual(cleared.status_code, 200, cleared.data)
        self.assertEqual(cleared.data["choices"], [])

    def test_invalid_choices(self):
        for choices in (None, "A,B", {}, ["A"], ["A", "B", "C"], ["", "B"], ["A", 2], ["A", " a "], ["x" * 301, "B"]):
            with self.subTest(choices=choices):
                result = self.api.post(self.collection, {"text": "Test", "choices": choices}, format="json")
                self.assertEqual(result.status_code, 400, result.data)
        self.assertFalse(self.question_list.questions.exists())

    def test_model_clean(self):
        question = Question(question_list=self.question_list, author=self.user, text="Test", choices=["A"])
        with self.assertRaises(ValidationError):
            question.full_clean()
        question.choices = [" A ", " B "]
        question.full_clean()
        self.assertEqual(question.choices, ["A", "B"])

    def test_unauthorized_creation(self):
        self.api.force_authenticate(self.other)
        result = self.api.post(self.collection, {"text": "Test", "choices": ["A", "B"]}, format="json")
        self.assertEqual(result.status_code, 403)

    def test_export_contains_choices(self):
        Question.objects.create(question_list=self.question_list, author=self.user, text="Test", choices=["A", "B"])
        result = self.api.get(reverse("account-export"))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["authored_questions"][0]["choices"], ["A", "B"])

    def parse(self, questions):
        payload = {"slug": "choices-test", "name": "Choices", "questions": questions}
        return parse_official_list(SimpleUploadedFile("choices.json", json.dumps(payload).encode("utf-8")))

    def test_import_mixed_and_duplicates(self):
        cards = [
            "Existing simple",
            {"text": "Tu préfères ?", "choices": ["A", "B"]},
            {"text": "Tu préfères ?", "choices": ["C", "D"], "answer": "C", "time_limit_seconds": 5},
            {"text": " tu préfères ? ", "choices": [" b ", "a"]},
        ]
        result = import_official_list(data=self.parse(cards), user=self.user)
        self.assertEqual(result.questions_created, 3)
        self.assertEqual(result.questions_skipped, 1)
        self.assertEqual(result.question_list.questions.get(text="Existing simple").choices, [])
        self.assertEqual(result.question_list.questions.get(answer="C").choices, ["C", "D"])
        repeat = import_official_list(data=self.parse(cards), user=self.user)
        self.assertEqual(repeat.questions_created, 0)
        self.assertEqual(repeat.questions_skipped, 4)

    def test_import_rejects_bad_choices(self):
        for choices in (None, ["A"], ["A", "A"]):
            with self.subTest(choices=choices):
                with self.assertRaises(ValidationError):
                    self.parse([{"text": "Test", "choices": choices}])


    def test_four_choices_json_and_guest_play(self):
        result = self.api.post(self.collection, {
            "text": "Classe ces villes.",
            "choices": [" A ", "B", "C", "D"],
            "answer": "B. B → A. A → D. D → C. C",
            "has_timer": True, "time_limit_seconds": 15,
        }, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(result.data["choices"], ["A", "B", "C", "D"])
        guest = APIClient().get(self.game)
        self.assertEqual(guest.status_code, 200, guest.data)
        card = guest.data["questions"][0]
        self.assertEqual(card["choices"], ["A", "B", "C", "D"])
        self.assertEqual(card["effective_time_limit_seconds"], 15)

        update = self.api.patch(self.detail(result.data["id"]), {
            "choices": json.dumps(["W", "X", "Y", "Z"]),
        }, format="multipart")
        self.assertEqual(update.status_code, 200, update.data)
        self.assertEqual(update.data["choices"], ["W", "X", "Y", "Z"])

    def test_four_choices_validate_and_import(self):
        for choices in (["A", "B", "C", " a "], ["A", "B", "C", ""],
                        ["A", "B", "C", "D", "E"]):
            result = self.api.post(self.collection, {
                "text": "Invalid", "choices": choices,
            }, format="json")
            self.assertEqual(result.status_code, 400, result.data)
            with self.assertRaises(ValidationError):
                self.parse([{"text": "Invalid", "choices": choices}])
        result = import_official_list(data=self.parse([{
            "text": "Classe", "choices": ["A", "B", "C", "D"],
            "answer": "D. D → C. C → B. B → A. A", "time_limit_seconds": 15,
        }]), user=self.user)
        card = result.question_list.questions.get()
        self.assertEqual(card.choices, ["A", "B", "C", "D"])
        self.assertEqual(card.effective_time_limit_seconds, 15)
