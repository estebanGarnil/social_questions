
import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Question, QuestionList


class OfficialListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="test-password-2026",
            display_name="Admin",
        )

        cls.user = User.objects.create_user(
            email="player@example.com",
            password="test-password-2026",
            display_name="Player",
        )

    def import_url(self):
        return reverse(
            "admin:question_lists_questionlist_import_json"
        )

    def make_upload(self, payload):
        return SimpleUploadedFile(
            "questions.json",
            json.dumps(
                payload,
                ensure_ascii=False,
            ).encode("utf-8"),
            content_type="application/json",
        )

    def payload(self):
        return {
            "slug": "tu-preferes",
            "name": "Tu préfères ?",
            "visibility": "public",
            "show_on_home": True,
            "display_order": 1,
            "color": "blue",
            "icon": "split",
            "questions": [
                "Voler ou devenir invisible ?",
                "Montagne ou mer ?",
            ],
        }

    def test_import_official_list(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.import_url(),
            {"file": self.make_upload(self.payload())},
        )

        self.assertEqual(response.status_code, 302)

        question_list = QuestionList.objects.get(
            official_slug="tu-preferes"
        )

        self.assertTrue(question_list.is_official)
        self.assertTrue(question_list.show_on_home)
        self.assertEqual(question_list.questions.count(), 2)

    def test_reimport_does_not_duplicate_questions(self):
        self.client.force_login(self.admin)

        payload = self.payload()

        self.client.post(
            self.import_url(),
            {"file": self.make_upload(payload)},
        )

        payload["questions"].append(
            "Voyager dans le passé ou dans le futur ?"
        )

        payload["questions"].append(
            "  MONTAGNE OU MER ?  "
        )

        response = self.client.post(
            self.import_url(),
            {"file": self.make_upload(payload)},
        )

        self.assertEqual(response.status_code, 302)

        question_list = QuestionList.objects.get(
            official_slug="tu-preferes",
        )

        self.assertEqual(
            question_list.questions.count(),
            3,
        )

        self.assertEqual(
            QuestionList.objects.filter(
                official_slug="tu-preferes",
            ).count(),
            1,
        )

    def test_invalid_import_creates_nothing(self):
        self.client.force_login(self.admin)

        payload = self.payload()
        payload["questions"].append("")

        response = self.client.post(
            self.import_url(),
            {"file": self.make_upload(payload)},
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            QuestionList.objects.filter(
                official_slug="tu-preferes",
            ).exists()
        )

    def test_staff_user_cannot_import_official_lists(self):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])

        self.client.force_login(self.user)

        response = self.client.post(
            self.import_url(),
            {"file": self.make_upload(self.payload())},
        )

        self.assertEqual(response.status_code, 403)

    def test_catalog_visibility_and_order(self):
        def create_list(name, **kwargs):
            defaults = {
                "visibility": "public",
                "is_official": True,
                "show_on_home": True,
            }

            defaults.update(kwargs)

            question_list = QuestionList.objects.create(
                owner=self.admin,
                name=name,
                **defaults,
            )

            Question.objects.create(
                question_list=question_list,
                author=self.admin,
                text="Question de test",
            )

            return question_list

        first = create_list(
            "Première liste",
            display_order=1,
        )

        second = create_list(
            "Deuxième liste",
            display_order=2,
        )

        create_list(
            "Liste masquée",
            show_on_home=False,
        )

        create_list(
            "Liste privée",
            visibility="private",
        )

        create_list(
            "Liste désactivée",
            is_active=False,
        )

        community = create_list(
            "Liste communautaire",
            is_official=False,
            show_on_home=False,
        )

        response = self.client.get(
            reverse("discovery-catalog")
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        official_ids = [
            item["id"]
            for item in data["official_lists"]
        ]

        community_ids = [
            item["id"]
            for item in data["community_lists"]
        ]

        self.assertEqual(
            official_ids,
            [str(first.id), str(second.id)],
        )

        self.assertEqual(
            community_ids,
            [str(community.id)],
        )

    def test_extended_icons_are_importable_and_exposed_in_catalog(self):
        self.client.force_login(self.admin)

        for icon in (
            "list-ordered",
            "ruler",
            "flag",
            "link",
            "trending-up",
            "message-circle-x",
            "arrow-down-up",
        ):
            with self.subTest(icon=icon):
                payload = self.payload()
                payload["icon"] = icon

                response = self.client.post(
                    self.import_url(),
                    {"file": self.make_upload(payload)},
                )
                self.assertEqual(response.status_code, 302)

                question_list = QuestionList.objects.get(
                    official_slug=payload["slug"],
                )
                self.assertEqual(question_list.icon, icon)
                self.assertEqual(question_list.questions.count(), 2)

                response = self.client.get(reverse("discovery-catalog"))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.json()["official_lists"][0]["icon"],
                    icon,
                )
