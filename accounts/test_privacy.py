import tempfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from accounts.models import UserFollow
from question_lists.models import (
    Collaboration, Exploration, Question, QuestionList, QuestionView, Subscription,
)

User = get_user_model()


class AccountPrivacyTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="alice@example.test", password="Strong-test-password-57", display_name="Alice",
        )
        self.other = User.objects.create_user(
            email="bob@example.test", password="Strong-test-password-58", display_name="Bob",
        )
        self.public = QuestionList.objects.create(
            owner=self.user, name="Public", visibility=QuestionList.Visibility.PUBLIC,
        )
        self.private = QuestionList.objects.create(owner=self.user, name="Private")
        self.foreign = QuestionList.objects.create(
            owner=self.other, name="Other public", visibility=QuestionList.Visibility.PUBLIC,
        )
        self.authored_public = Question.objects.create(
            question_list=self.public, author=self.user, text="My public question",
        )
        self.authored_foreign = Question.objects.create(
            question_list=self.foreign, author=self.user, text="My contribution", answer="Answer",
        )
        self.others_private = Question.objects.create(
            question_list=self.private, author=self.other, text="Their private contribution",
        )
        self.others_public = Question.objects.create(
            question_list=self.public, author=self.other, text="Their public contribution",
        )
        self.other_secret = Question.objects.create(
            question_list=self.foreign, author=self.other, text="Other content",
        )
        Subscription.objects.create(user=self.user, question_list=self.foreign)
        Collaboration.objects.create(user=self.user, question_list=self.foreign, role=Collaboration.Role.CONTRIBUTOR)
        Collaboration.objects.create(user=self.other, question_list=self.public, role=Collaboration.Role.ADMINISTRATOR)
        UserFollow.objects.create(follower=self.user, followed=self.other)
        UserFollow.objects.create(follower=self.other, followed=self.user)
        self.user_exploration = Exploration.objects.create(user=self.user, question_list=self.foreign)
        QuestionView.objects.create(exploration=self.user_exploration, question=self.other_secret)
        self.other_exploration = Exploration.objects.create(user=self.other, question_list=self.private)
        QuestionView.objects.create(exploration=self.other_exploration, question=self.others_private)
        self.client.force_authenticate(self.user)

    def test_export_is_private_and_excludes_secrets_and_other_users_content(self):
        response = self.client.get(reverse("account-export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("attachment", response["Content-Disposition"])
        payload = response.json()
        self.assertEqual(payload["account"]["email"], self.user.email)
        self.assertEqual(len(payload["owned_lists"]), 2)
        self.assertEqual(len(payload["authored_questions"]), 2)
        self.assertEqual(len(payload["following"]), 1)
        self.assertEqual(len(payload["question_views"]), 1)
        self.assertNotContains(response, self.other.email)
        self.assertNotContains(response, "Other content")
        self.assertNotContains(response, self.user.password)
        self.assertNotContains(response, "Strong-test-password")

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(reverse("account-export")).status_code, 401)
        self.assertEqual(self.client.delete(reverse("me"), {}, format="json").status_code, 401)

    def test_requires_password_and_explicit_confirmation(self):
        for body in (
            {},
            {"password": "wrong", "confirm": True},
            {"password": "Strong-test-password-57", "confirm": False},
        ):
            response = self.client.delete(reverse("me"), body, format="json")
            self.assertEqual(response.status_code, 400)
            self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_staff_is_protected(self):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])
        response = self.client.delete(reverse("me"), {"password": "Strong-test-password-57", "confirm": True}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_official_list_owner_is_protected(self):
        self.public.is_official = True
        self.public.save(update_fields=["is_official"])
        response = self.client.delete(reverse("me"), {"password": "Strong-test-password-57", "confirm": True}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_erases_account_keeps_public_and_collaborative_content(self):
        user_id = self.user.pk
        token = RefreshToken.for_user(self.user)
        access_token = str(token.access_token)
        response = self.client.delete(reverse("me"), {"password": "Strong-test-password-57", "confirm": True}, format="json")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=user_id).exists())
        self.assertFalse(QuestionList.objects.filter(pk=self.private.pk).exists())
        self.assertFalse(Question.objects.filter(pk=self.others_private.pk).exists())
        self.assertFalse(Exploration.objects.filter(pk=self.other_exploration.pk).exists())
        self.public.refresh_from_db()
        self.assertIsNone(self.public.owner_id)
        self.assertTrue(self.public.is_active)
        self.authored_public.refresh_from_db()
        self.authored_foreign.refresh_from_db()
        self.others_public.refresh_from_db()
        self.assertIsNone(self.authored_public.author_id)
        self.assertIsNone(self.authored_foreign.author_id)
        self.assertEqual(self.others_public.author_id, self.other.pk)
        self.assertTrue(Collaboration.objects.filter(user=self.other, question_list=self.public).exists())
        for model in (Subscription, Collaboration, Exploration, OutstandingToken):
            self.assertFalse(model.objects.filter(user_id=user_id).exists())
        self.assertFalse(UserFollow.objects.filter(follower_id=user_id).exists())
        self.assertFalse(UserFollow.objects.filter(followed_id=user_id).exists())

        anonymous = APIClient()
        result = anonymous.get(f"/api/lists/{self.public.pk}/play/")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(len(result.json()["questions"]), 2)
        result = anonymous.get(f"/api/lists/{self.public.pk}/")
        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.json()["owner"])

        anonymous.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        self.assertEqual(anonymous.get(reverse("account-export")).status_code, 401)

        # The email is released for a future, independent account.
        new_user = User.objects.create_user(email=self.user.email, password="Different-password-99", display_name="New")
        self.assertNotEqual(new_user.pk, user_id)

    def test_deleted_public_list_is_not_restored(self):
        self.public.soft_delete()
        response = self.client.delete(reverse("me"), {"password": "Strong-test-password-57", "confirm": True}, format="json")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(QuestionList.objects.filter(pk=self.public.pk).exists())

    def test_private_media_cleanup_preserves_referenced_media(self):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            storage = Question._meta.get_field("image").storage
            removed = storage.save("questions/remove.txt", ContentFile(b"remove"))
            shared = storage.save("questions/shared.txt", ContentFile(b"shared"))
            self.others_private.image = removed
            self.others_private.save(update_fields=["image"])
            Question.objects.create(question_list=self.private, author=self.user, text="Shared private", image=shared)
            self.others_public.image = shared
            self.others_public.save(update_fields=["image"])
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.delete(reverse("me"), {"password": "Strong-test-password-57", "confirm": True}, format="json")
            self.assertEqual(response.status_code, 204)
            self.assertFalse(storage.exists(removed))
            self.assertTrue(storage.exists(shared))
