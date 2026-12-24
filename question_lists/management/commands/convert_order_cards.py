import json

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from question_lists.choices import normalize_choices
from question_lists.models import Question, QuestionList
from question_lists.order_cards import split_order_card, validate_order_answer


class Command(BaseCommand):
    help = "Convert the audited Dans le bon ordre list to four structured choices."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Persist validated changes.")
        parser.add_argument("--expected-count", type=int, default=290)

    def handle(self, *args, **options):
        with transaction.atomic():
            try:
                item = QuestionList.objects.select_for_update().get(
                    is_official=True, is_active=True, official_slug="dans-le-bon-ordre",
                )
            except QuestionList.DoesNotExist as exc:
                raise CommandError("Liste officielle Dans le bon ordre introuvable.") from exc

            cards = list(Question.objects.select_for_update().filter(
                question_list=item, is_active=True,
            ).order_by("position", "id"))
            if not cards or len(cards) != options["expected_count"]:
                raise CommandError(
                    f"{len(cards)} questions actives, attendu : {options['expected_count']}. "
                    "Vérifiez que le correctif d'audit a été appliqué avant la conversion."
                )
            updated = []
            already = 0
            keys = set()
            for card in cards:
                try:
                    if card.choices == []:
                        card.text, card.choices = split_order_card(card.text, card.answer)
                        card.full_clean(validate_unique=False, validate_constraints=False)
                        updated.append(card)
                    elif len(card.choices) == 4:
                        if normalize_choices(card.choices) != card.choices:
                            raise ValueError("Choix non normalisés.")
                        validate_order_answer(card.choices, card.answer)
                        already += 1
                    else:
                        raise ValueError("Nombre de choix inattendu.")
                    key = (" ".join(card.text.split()).casefold(), tuple(sorted(
                        " ".join(c.split()).casefold() for c in card.choices
                    )))
                    if key in keys:
                        raise ValueError("Question en double après conversion.")
                    keys.add(key)
                except (ValueError, ValidationError, TypeError) as exc:
                    raise CommandError(f"Carte {card.pk}, position {card.position}: {exc}") from exc

            if options["apply"]:
                for card in updated:
                    card.save(update_fields=["text", "choices", "updated_at"])

            self.stdout.write(json.dumps({
                "mode": "APPLIED" if options["apply"] else "DRY RUN",
                "slug": item.official_slug,
                "active_count": len(cards),
                "converted": len(updated),
                "already_converted": already,
                "after_active": len(cards),
            }, ensure_ascii=False, indent=2))
