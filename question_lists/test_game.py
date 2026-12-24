
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User

from .models import (
    Collaboration,
    Exploration,
    Question,
    QuestionList,
    QuestionView,
)


class GameApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="owner-game@example.com",
            password="test-password-2026",
            display_name="Owner",
        )

        cls.player = User.objects.create_user(
            email="player-game@example.com",
            password="test-password-2026",
            display_name="Player",
        )

        cls.public_list = QuestionList.objects.create(
            owner=cls.owner,
            name="Liste publique",
            description="Répondez à tour de rôle.\nNe répétez pas les réponses.",
            visibility=QuestionList.Visibility.PUBLIC,
            is_official=True,
            color=QuestionList.Color.BLUE,
        )

        cls.private_list = QuestionList.objects.create(
            owner=cls.owner,
            name="Liste privée",
            description="Règles privées",
            visibility=QuestionList.Visibility.PRIVATE,
        )

        cls.active_question = Question.objects.create(
            question_list=cls.public_list,
            author=cls.owner,
            text="Question publique active",
        )

        Question.objects.create(
            question_list=cls.public_list,
            author=cls.owner,
            text="Question publique désactivée",
            is_active=False,
        )

        Question.objects.create(
            question_list=cls.private_list,
            author=cls.owner,
            text="Question privée",
        )

    def game_url(self, question_list):
        return reverse(
            "list-game",
            kwargs={
                "list_id": question_list.id,
            },
        )

    def test_guest_can_play_public_list(self):
        response = self.client.get(
            self.game_url(self.public_list),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["name"],
            self.public_list.name,
        )

        self.assertEqual(response.data["description"], self.public_list.description)

        self.assertEqual(
            response.data["color"],
            "blue",
        )

        self.assertEqual(
            len(response.data["questions"]),
            1,
        )

        self.assertEqual(
            str(response.data["questions"][0]["id"]),
            str(self.active_question.id),
        )

    def test_guest_cannot_play_private_list(self):
        response = self.client.get(
            self.game_url(self.private_list),
        )

        self.assertEqual(response.status_code, 404)

    def test_outsider_cannot_play_private_list(self):
        self.client.force_authenticate(
            user=self.player,
        )

        response = self.client.get(
            self.game_url(self.private_list),
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_can_play_private_list(self):
        self.client.force_authenticate(
            user=self.owner,
        )

        response = self.client.get(
            self.game_url(self.private_list),
        )

        self.assertEqual(response.status_code, 200)

    def test_owner_receives_private_list_description(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.game_url(self.private_list))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["description"], "Règles privées")

    def test_collaborator_can_play_private_list(self):
        Collaboration.objects.create(
            question_list=self.private_list,
            user=self.player,
            role=Collaboration.Role.CONTRIBUTOR,
        )

        self.client.force_authenticate(
            user=self.player,
        )

        response = self.client.get(
            self.game_url(self.private_list),
        )

        self.assertEqual(response.status_code, 200)

    def test_inactive_list_is_not_accessible(self):
        self.public_list.is_active = False
        self.public_list.save(
            update_fields=["is_active"],
        )

        response = self.client.get(
            self.game_url(self.public_list),
        )

        self.assertEqual(response.status_code, 404)

    def test_game_does_not_create_history(self):
        self.client.force_authenticate(
            user=self.player,
        )

        response = self.client.get(
            self.game_url(self.public_list),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Exploration.objects.count(), 0)
        self.assertEqual(QuestionView.objects.count(), 0)

    def test_empty_list_returns_empty_questions(self):
        empty_list = QuestionList.objects.create(
            owner=self.owner,
            name="Liste vide",
            visibility=QuestionList.Visibility.PUBLIC,
        )

        response = self.client.get(
            self.game_url(empty_list),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["description"], "")
        self.assertEqual(
            response.data["questions"],
            [],
        )
