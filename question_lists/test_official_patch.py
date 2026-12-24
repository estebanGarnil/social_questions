import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Question, QuestionList
from .official_patch import fingerprint


class OfficialPatchTests(TestCase):
    def setUp(self):
        self.item = QuestionList.objects.create(
            name="Quiz", official_slug="quiz", is_official=True,
            visibility="public",
        )
        self.old = Question.objects.create(
            question_list=self.item, text="Avant ?", position=0,
        )
        self.removed = Question.objects.create(
            question_list=self.item, text="Ancienne carte", position=1,
        )
        self.other = QuestionList.objects.create(name="Personal")
        self.foreign = Question.objects.create(
            question_list=self.other, text="Autre liste",
        )
        output = StringIO()
        call_command("export_official_lists", stdout=output, no_color=True, slug="quiz")
        exported = json.loads(output.getvalue())["lists"][0]
        self.new_id = str(uuid4())
        self.patch = {
            "format": "dancefloor.official-list-patch", "version": 1,
            "list_id": str(self.item.id), "slug": "quiz",
            "base_sha256": fingerprint(exported), "expected_active_count": 2,
            "changes": [
                {"id": str(self.old.id), "set": {
                    "text": "Après ?", "answer": "Oui", "has_timer": True,
                    "time_limit_seconds": 5,
                }},
                {"id": str(self.removed.id), "set": {"is_active": False}},
            ],
            "add": [{"id": self.new_id, "text": "Nouvelle carte"}],
        }

    def run_patch(self, apply=False):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "patch.json"
            path.write_text(json.dumps(self.patch), encoding="utf-8")
            output = StringIO()
            call_command(
                "apply_official_list_patch", str(path),
                apply=apply, stdout=output, no_color=True,
            )
            return json.loads(output.getvalue())

    def assert_unchanged(self):
        self.old.refresh_from_db()
        self.removed.refresh_from_db()
        self.assertEqual(self.old.text, "Avant ?")
        self.assertTrue(self.removed.is_active)
        self.assertEqual(self.item.questions.count(), 2)

    def test_preview_has_no_side_effects(self):
        result = self.run_patch()
        self.assertEqual(result["mode"], "DRY RUN")
        self.assertEqual(result["after_active"], 2)
        self.assert_unchanged()

    def test_apply_preserves_ids_and_marks_deleted(self):
        result = self.run_patch(apply=True)
        self.assertEqual(result["mode"], "APPLIED")
        self.old.refresh_from_db()
        self.removed.refresh_from_db()
        self.assertEqual(self.old.text, "Après ?")
        self.assertEqual(self.old.answer, "Oui")
        self.assertEqual(self.old.effective_time_limit_seconds, 5)
        self.assertFalse(self.removed.is_active)
        self.assertIsNotNone(self.removed.deleted_at)
        self.assertEqual(self.item.questions.count(), 3)
        new = self.item.questions.get(id=self.new_id)
        self.assertEqual(new.position, 2)
        self.assertTrue(new.is_active)
        with self.assertRaises(CommandError):
            self.run_patch(apply=True)

    def test_stale_patch_rejected(self):
        self.old.text = "Modification concurrente"
        self.old.save()
        with self.assertRaisesMessage(CommandError, "Stale patch"):
            self.run_patch(apply=True)
        self.removed.refresh_from_db()
        self.assertTrue(self.removed.is_active)

    def test_foreign_question_rejected(self):
        self.patch["changes"].append({
            "id": str(self.foreign.id), "set": {"text": "Interdit"},
        })
        with self.assertRaises(CommandError):
            self.run_patch(apply=True)
        self.assert_unchanged()

    def test_duplicate_rejected(self):
        self.patch["add"][0]["text"] = "Après ?"
        with self.assertRaisesMessage(CommandError, "Duplicate active card"):
            self.run_patch(apply=True)
        self.assert_unchanged()

    def test_invalid_timer_rejected(self):
        self.patch["changes"][0]["set"]["has_timer"] = False
        with self.assertRaises(CommandError):
            self.run_patch(apply=True)
        self.assert_unchanged()

    def test_wrong_expected_count_rejected(self):
        self.patch["expected_active_count"] = 99
        with self.assertRaises(CommandError):
            self.run_patch(apply=True)
        self.assert_unchanged()
