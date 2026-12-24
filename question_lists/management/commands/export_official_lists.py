import json

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Prefetch
from django.utils import timezone

from question_lists.models import Question, QuestionList


class Command(BaseCommand):
    help = "Export official lists and their cards as JSON for content auditing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--slug",
            help="Export only the official list with this slug.",
        )

    def handle(self, *args, **options):
        lists = QuestionList.objects.filter(is_official=True)
        if options["slug"] is not None:
            lists = lists.filter(official_slug=options["slug"])

        lists = lists.order_by(
            "display_order", "name", "id"
        ).prefetch_related(
            Prefetch(
                "questions",
                queryset=Question.objects.order_by(
                    "position", "created_at", "id"
                ),
            )
        )

        exported_lists = []

        for item in lists:
            questions = [
                {
                    "id": str(question.id),
                    "position": question.position,
                    "text": question.text,
                    "choices": question.choices,
                    "answer": question.answer,
                    "has_timer": question.has_timer,
                    "time_limit_seconds": question.time_limit_seconds,
                    "effective_time_limit_seconds": (
                        question.effective_time_limit_seconds
                    ),
                    "has_image": bool(question.image),
                    "is_active": question.is_active,
                }
                for question in item.questions.all()
            ]

            exported_lists.append({
                "id": str(item.id),
                "slug": item.official_slug,
                "name": item.name,
                "description": item.description,
                "visibility": item.visibility,
                "is_active": item.is_active,
                "show_on_home": item.show_on_home,
                "display_order": item.display_order,
                "color": item.color,
                "icon": item.icon,
                "default_time_limit_seconds": (
                    item.default_time_limit_seconds
                ),
                "question_count": len(questions),
                "active_question_count": sum(
                    question["is_active"] for question in questions
                ),
                "questions": questions,
            })

        if options["slug"] is not None and not exported_lists:
            raise CommandError(
                f"No official list found with slug {options['slug']!r}."
            )

        payload = {
            "format": "dancefloor.official-list-audit",
            "version": 1,
            "exported_at": timezone.now().isoformat(),
            "list_count": len(exported_lists),
            "question_count": sum(
                item["question_count"] for item in exported_lists
            ),
            "lists": exported_lists,
        }

        self.stdout.write(
            json.dumps(payload, ensure_ascii=False, indent=2)
        )
