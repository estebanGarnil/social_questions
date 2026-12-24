from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Question, QuestionList, Exploration, QuestionView


class OfflinePackTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email="offline-owner@example.com",
            password="test-password-2026",
            display_name="Offline owner",
        )
        def make_list(name, **changes):
            fields = {
                "name": name, "owner": cls.owner,
                "visibility": "public", "is_official": True,
                "show_on_home": True, "is_active": True,
                "default_time_limit_seconds": 5,
            }
            fields.update(changes)
            item = QuestionList.objects.create(**fields)
            Question.objects.create(question_list=item, text=name + " question")
            return item

        cls.public = make_list("Classic", display_order=10)
        cls.first = make_list("First", display_order=1)
        Question.objects.create(question_list=cls.public, text="Timed",
                                answer="Answer", has_timer=True)
        Question.objects.create(question_list=cls.public, text="Disabled", is_active=False)
        make_list("Private", visibility="private")
        make_list("Community", is_official=False, show_on_home=False)
        make_list("Hidden", show_on_home=False)
        make_list("Inactive", is_active=False)
        with_image = make_list("Image")
        Question.objects.create(question_list=with_image, text="Image card",
                                image="questions/test.png")

    def test_guest_pack_is_public_and_complete(self):
        response = self.client.get(reverse("discovery-offline"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(response.data["version"], 1)
        self.assertEqual(response.data["catalog"]["community_lists"], [])
        catalog = response.data["catalog"]["official_lists"]
        games = response.data["games"]
        self.assertEqual([x["name"] for x in games], ["First", "Classic"])
        self.assertEqual([x["name"] for x in catalog], ["First", "Classic"])
        self.assertEqual(catalog[1]["question_count"], 2)
        self.assertIsNone(catalog[1]["owner"])
        self.assertIsNone(catalog[1]["current_user_role"])
        self.assertIsNone(catalog[1]["progress"])
        self.assertEqual({q["text"] for q in games[1]["questions"]},
                         {"Classic question", "Timed"})
        timed = next(q for q in games[1]["questions"] if q["text"] == "Timed")
        self.assertEqual(timed["answer"], "Answer")
        self.assertEqual(timed["effective_time_limit_seconds"], 5)
        self.assertEqual(Exploration.objects.count(), 0)
        self.assertEqual(QuestionView.objects.count(), 0)

    def test_owner_gets_same_public_snapshot(self):
        guest = self.client.get(reverse("discovery-offline")).json()
        self.client.force_authenticate(user=self.owner)
        logged_in = self.client.get(reverse("discovery-offline")).json()
        self.assertEqual(guest, logged_in)

    def test_invalid_token_does_not_change_public_snapshot(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(self.client.get(reverse("discovery-offline")).status_code, 200)
