
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User

from .models import (
    Collaboration,
    Question,
    QuestionList,
)


class BulkQuestionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="bulk-owner@example.com",
            password="test-password-2026",
            display_name="Owner",
        )

        cls.contributor = User.objects.create_user(
            email="bulk-contributor@example.com",
            password="test-password-2026",
            display_name="Contributor",
        )

        cls.outsider = User.objects.create_user(
            email="bulk-outsider@example.com",
            password="test-password-2026",
            display_name="Outsider",
        )

        cls.question_list = QuestionList.objects.create(
            owner=cls.owner,
            name="Liste de test",
            visibility=QuestionList.Visibility.PUBLIC,
        )

        Collaboration.objects.create(
            question_list=cls.question_list,
            user=cls.contributor,
            role=Collaboration.Role.CONTRIBUTOR,
        )

    def bulk_url(self):
        return reverse(
            "question-bulk",
            kwargs={
                "list_id": self.question_list.id,
            },
        )

    def test_owner_can_add_multiple_questions(self):
        self.client.force_authenticate(
            user=self.owner,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": [
                    "Première question",
                    "Deuxième question",
                    "Troisième question",
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["added_count"], 3)
        self.assertEqual(response.data["skipped_count"], 0)

        self.assertEqual(
            self.question_list.questions.count(),
            3,
        )

    def test_contributor_can_add_questions(self):
        self.client.force_authenticate(
            user=self.contributor,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": ["Nouvelle question"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        question = self.question_list.questions.get()

        self.assertEqual(
            question.author,
            self.contributor,
        )

    def test_duplicates_are_skipped(self):
        Question.objects.create(
            question_list=self.question_list,
            author=self.owner,
            text="Question existante",
        )

        self.client.force_authenticate(
            user=self.owner,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": [
                    " QUESTION EXISTANTE ",
                    "Nouvelle question",
                    "Nouvelle question",
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["added_count"],
            1,
        )

        self.assertEqual(
            response.data["skipped_count"],
            2,
        )

        self.assertEqual(
            self.question_list.questions.count(),
            2,
        )

    def test_outsider_cannot_add_questions(self):
        self.client.force_authenticate(
            user=self.outsider,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": ["Question interdite"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_guest_cannot_add_questions(self):
        response = self.client.post(
            self.bulk_url(),
            {
                "questions": ["Question interdite"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_invalid_batch_creates_nothing(self):
        self.client.force_authenticate(
            user=self.owner,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": [
                    "Question valide",
                    "",
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            self.question_list.questions.exists()
        )

    def test_private_list_is_hidden_from_outsider(self):
        self.question_list.visibility = (
            QuestionList.Visibility.PRIVATE
        )

        self.question_list.save(
            update_fields=["visibility"],
        )

        self.client.force_authenticate(
            user=self.outsider,
        )

        response = self.client.post(
            self.bulk_url(),
            {
                "questions": ["Question interdite"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 404)
