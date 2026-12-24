import json
from collections import Counter
from pathlib import Path
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from question_lists.models import MAX_ANSWER_LENGTH, MAX_TIMER_SECONDS, Question, QuestionList
from question_lists.official_patch import EDITABLE, card_key, fingerprint

MAX_PATCH_BYTES = 5 * 1024 * 1024
MAX_OPERATIONS = 5000


def require(condition, message):
    if not condition:
        raise CommandError(message)


def object_keys(value, keys, label):
    require(
        isinstance(value, dict) and set(value) == set(keys),
        f"{label}: invalid or missing fields.",
    )


def parse_id(value):
    try:
        require(isinstance(value, str), "UUID must be a string.")
        parsed = UUID(value)
        require(str(parsed) == value, f"Non-canonical UUID: {value}")
        return parsed
    except (ValueError, TypeError, AttributeError) as exc:
        raise CommandError(f"Invalid UUID: {value!r}") from exc


def validate_values(values):
    require(isinstance(values, dict) and bool(values), "Empty or invalid changes.")
    require(set(values) <= EDITABLE, "Unknown or forbidden card field.")
    for key, value in values.items():
        if key == "text":
            require(isinstance(value, str) and 0 < len(value.strip()) <= 4000,
                    "Invalid card text.")
            values[key] = value.strip()
        elif key == "answer":
            require(isinstance(value, str) and len(value.strip()) <= MAX_ANSWER_LENGTH,
                    "Invalid answer.")
            values[key] = value.strip()
        elif key in ("has_timer", "is_active"):
            require(type(value) is bool, f"{key} must be a boolean.")
        elif key == "time_limit_seconds":
            require(value is None or (
                type(value) is int and 1 <= value <= MAX_TIMER_SECONDS
            ), "Invalid timer duration.")
        elif key == "choices":
            require(isinstance(value, list) and all(isinstance(c, str) for c in value),
                    "Invalid choices.")
    return values


def snapshot_card(q):
    return {
        "id": str(q.id), "position": q.position, "text": q.text,
        "choices": q.choices, "answer": q.answer, "has_timer": q.has_timer,
        "time_limit_seconds": q.time_limit_seconds, "has_image": bool(q.image),
        "is_active": q.is_active,
    }


def snapshot(item, cards):
    return {
        "id": str(item.id), "slug": item.official_slug,
        "is_active": item.is_active,
        "default_time_limit_seconds": item.default_time_limit_seconds,
        "questions": [snapshot_card(q) for q in cards],
    }


class Command(BaseCommand):
    help = "Preview or apply an audited patch to exactly one official list."

    def add_arguments(self, parser):
        parser.add_argument("patch", help="Path to the JSON patch inside the container.")
        parser.add_argument("--apply", action="store_true", help="Persist validated changes.")

    def handle(self, *args, **options):
        try:
            path = Path(options["patch"])
            with path.open("rb") as stream:
                raw = stream.read(MAX_PATCH_BYTES + 1)
            require(len(raw) <= MAX_PATCH_BYTES, "Patch is too large.")
            patch = json.loads(raw.decode("utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise CommandError(f"Unable to read patch: {exc}") from exc

        object_keys(patch, (
            "format", "version", "list_id", "slug", "base_sha256",
            "expected_active_count", "changes", "add",
        ), "Patch")
        require(patch["format"] == "dancefloor.official-list-patch"
                and type(patch["version"]) is int and patch["version"] == 1,
                "Unsupported patch format.")
        list_id = parse_id(patch["list_id"])
        require(isinstance(patch["slug"], str) and bool(patch["slug"]), "Invalid slug.")
        require(type(patch["expected_active_count"]) is int
                and patch["expected_active_count"] >= 0, "Invalid expected count.")
        require(isinstance(patch["changes"], list) and isinstance(patch["add"], list),
                "Changes and add must be arrays.")
        require(0 < len(patch["changes"]) + len(patch["add"]) <= MAX_OPERATIONS,
                "Invalid number of operations.")

        try:
            with transaction.atomic():
                # Serializes patches and locks the existing cards for stale-data checks.
                item = QuestionList.objects.select_for_update().get(
                    id=list_id, official_slug=patch["slug"],
                    is_official=True, is_active=True,
                )
                cards = list(Question.objects.select_for_update().filter(
                    question_list=item
                ).order_by("position", "id"))
                before = snapshot(item, cards)
                require(fingerprint(before) == patch["base_sha256"],
                        "Stale patch: export this official list again before applying.")

                by_id = {str(q.id): q for q in cards}
                seen = set()
                changed = []
                added = []
                old_cards = {q["id"]: q for q in before["questions"]}
                counters = Counter()

                for op in patch["changes"]:
                    object_keys(op, ("id", "set"), "Change")
                    parse_id(op["id"])
                    qid = op["id"]
                    require(qid in by_id and qid not in seen,
                            f"Unknown, foreign or repeated card: {qid}")
                    seen.add(qid)
                    values = validate_values(dict(op["set"]) if isinstance(op["set"], dict) else op["set"])
                    q = by_id[qid]
                    old_active = q.is_active
                    # Only explicitly requested fields can change.
                    for field, value in values.items():
                        setattr(q, field, value)
                    if old_active != q.is_active:
                        q.deleted_at = None if q.is_active else timezone.now()
                        counters["reactivated" if q.is_active else "disabled"] += 1
                    if set(values) - {"is_active"}:
                        counters["edited"] += 1
                    q.full_clean(validate_unique=False, validate_constraints=False)
                    changed.append((q, set(values) | {"deleted_at"} if old_active != q.is_active else set(values)))

                position = max((q.position for q in cards), default=-1) + 1
                for op in patch["add"]:
                    require(isinstance(op, dict) and "id" in op and "text" in op,
                            "New card must have an id and text.")
                    qid = str(parse_id(op["id"]))
                    require(qid not in seen and qid not in by_id,
                            f"Repeated card ID: {qid}")
                    seen.add(qid)
                    values = validate_values({k: v for k, v in op.items() if k != "id"})
                    require(values.get("is_active", True), "New cards must be active.")
                    q = Question(
                        id=UUID(qid), question_list=item, author=None,
                        position=position, **values,
                    )
                    q.full_clean(validate_unique=False, validate_constraints=False)
                    position += 1
                    added.append(q)
                require(not Question.objects.filter(id__in=[q.id for q in added]).exists(),
                        "A new card UUID already exists.")

                after = snapshot(item, cards + added)
                active = [q for q in after["questions"] if q["is_active"]]
                counts = Counter(card_key(q) for q in active)
                # Existing duplicate cards do not block unrelated corrections.
                for q in active:
                    old = old_cards.get(q["id"])
                    if old is None or not old["is_active"] or card_key(q) != card_key(old):
                        require(counts[card_key(q)] == 1,
                                f"Duplicate active card after patch: {q['id']}")
                require(len(active) == patch["expected_active_count"],
                        f"Unexpected active count: {len(active)}.")

                if options["apply"]:
                    for q, fields in changed:
                        q.save(update_fields=sorted(fields | {"updated_at"}))
                    Question.objects.bulk_create(added)
                summary = {
                    "mode": "APPLIED" if options["apply"] else "DRY RUN",
                    "slug": item.official_slug,
                    "before_active": sum(q["is_active"] for q in before["questions"]),
                    "edited": counters["edited"],
                    "disabled": counters["disabled"],
                    "reactivated": counters["reactivated"],
                    "added": len(added),
                    "after_active": len(active),
                }
        except QuestionList.DoesNotExist as exc:
            raise CommandError("Official active list not found.") from exc
        except ValidationError as exc:
            raise CommandError(f"Card validation failed: {exc}") from exc

        self.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2))
