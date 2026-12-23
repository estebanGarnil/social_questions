
import json
import re
from dataclasses import dataclass

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max

from .choices import normalize_choices
from .models import MAX_ANSWER_LENGTH, MAX_TIMER_SECONDS, Question, QuestionList


MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_QUESTIONS = 5000
MAX_QUESTION_LENGTH = 4000

ALLOWED_FIELDS = {
    "slug",
    "name",
    "description",
    "visibility",
    "show_on_home",
    "display_order",
    "color",
    "icon",
    "questions",
    "default_time_limit_seconds",
}


@dataclass
class OfficialListData:
    slug: str
    metadata: dict
    questions: list[dict]


@dataclass
class OfficialImportResult:
    question_list: QuestionList
    list_created: bool
    questions_created: int
    questions_skipped: int


def normalize_question(text: str) -> str:
    """Normalize text for duplicate detection."""

    return " ".join(text.split()).casefold()


def card_key(text, choices):
    # Reversed choices represent the same dilemma, not a new card.
    return normalize_question(text), tuple(sorted(normalize_question(choice) for choice in choices))


def parse_official_list(uploaded_file) -> OfficialListData:
    """Read and validate an official question list JSON file."""

    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValidationError(
            "Le fichier ne doit pas dépasser 2 Mo."
        )

    try:
        raw = uploaded_file.read(MAX_FILE_SIZE + 1)

        if len(raw) > MAX_FILE_SIZE:
            raise ValidationError(
                "Le fichier ne doit pas dépasser 2 Mo."
            )

        payload = json.loads(raw.decode("utf-8-sig"))

    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationError(
            "Le fichier doit contenir du JSON valide encodé en UTF-8."
        )

    if not isinstance(payload, dict):
        raise ValidationError(
            "Le fichier doit contenir un objet JSON."
        )

    unknown_fields = set(payload) - ALLOWED_FIELDS

    if unknown_fields:
        raise ValidationError(
            "Champs inconnus : "
            + ", ".join(sorted(unknown_fields))
        )

    # Stable list identifier

    slug = payload.get("slug")

    if (
        not isinstance(slug, str)
        or len(slug) > 100
        or not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*",
            slug,
        )
    ):
        raise ValidationError(
            "Le slug doit contenir uniquement des lettres "
            "minuscules, des chiffres et des tirets."
        )

    # List name

    name = payload.get("name")

    if not isinstance(name, str) or not name.strip():
        raise ValidationError(
            "Le nom de la liste est obligatoire."
        )

    name = name.strip()

    if len(name) > 200:
        raise ValidationError(
            "Le nom ne doit pas dépasser 200 caractères."
        )

    metadata = {
        "name": name,
    }

    # Description

    if "description" in payload:
        description = payload["description"]

        if not isinstance(description, str):
            raise ValidationError(
                "La description doit être une chaîne de caractères."
            )

        if len(description) > 5000:
            raise ValidationError(
                "La description est trop longue."
            )

        metadata["description"] = description.strip()

    # Visibility

    if "visibility" in payload:
        visibility = payload["visibility"]

        if visibility not in QuestionList.Visibility.values:
            raise ValidationError(
                "La visibilité doit être public ou private."
            )

        metadata["visibility"] = visibility

    # Homepage visibility

    if "show_on_home" in payload:
        show_on_home = payload["show_on_home"]

        if not isinstance(show_on_home, bool):
            raise ValidationError(
                "show_on_home doit être true ou false."
            )

        metadata["show_on_home"] = show_on_home

    # Display order

    if "display_order" in payload:
        display_order = payload["display_order"]

        if (
            type(display_order) is not int
            or not 0 <= display_order <= 32767
        ):
            raise ValidationError(
                "display_order doit être un entier positif "
                "compris entre 0 et 32767."
            )

        metadata["display_order"] = display_order

    # Color

    if "color" in payload:
        color = payload["color"]

        if color not in QuestionList.Color.values:
            raise ValidationError(
                "Couleur invalide. Valeurs autorisées : "
                + ", ".join(QuestionList.Color.values)
            )

        metadata["color"] = color

    # Icon

    if "icon" in payload:
        icon = payload["icon"]

        if icon not in QuestionList.Icon.values:
            raise ValidationError(
                "Icône invalide. Valeurs autorisées : "
                + ", ".join(QuestionList.Icon.values)
            )

        metadata["icon"] = icon

    if "default_time_limit_seconds" in payload:
        duration = payload["default_time_limit_seconds"]
        if type(duration) is not int or not 1 <= duration <= MAX_TIMER_SECONDS:
            raise ValidationError(
                f"La durée par défaut doit être comprise entre 1 et {MAX_TIMER_SECONDS} secondes."
            )
        metadata["default_time_limit_seconds"] = duration

    # Questions

    questions = payload.get("questions")

    if not isinstance(questions, list) or not questions:
        raise ValidationError(
            "Le champ questions doit contenir "
            "une liste non vide de questions."
        )

    if len(questions) > MAX_QUESTIONS:
        raise ValidationError(
            f"Le fichier ne doit pas dépasser "
            f"{MAX_QUESTIONS} questions."
        )

    validated_questions = []

    for index, question in enumerate(questions, start=1):
        label = f"La question n°{index}"
        if isinstance(question, str):
            question = {"text": question}
        if not isinstance(question, dict):
            raise ValidationError(f"{label} doit être une chaîne ou un objet.")

        unknown = set(question) - {"text", "answer", "has_timer", "time_limit_seconds", "choices"}
        if unknown:
            raise ValidationError(f"{label} contient des champs inconnus : " + ", ".join(sorted(unknown)))

        text = question.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValidationError(f"{label} doit contenir un texte non vide.")
        if len(text.strip()) > MAX_QUESTION_LENGTH:
            raise ValidationError(f"{label} est trop longue.")

        try:
            choices = normalize_choices(question.get("choices", []))
        except ValidationError as error:
            raise ValidationError(f"{label} : " + " ".join(error.messages)) from error

        answer = question.get("answer", "")
        if not isinstance(answer, str) or len(answer.strip()) > MAX_ANSWER_LENGTH:
            raise ValidationError(f"La réponse de la question n°{index} est invalide.")

        duration = question.get("time_limit_seconds")
        if duration is not None and (
            type(duration) is not int or not 1 <= duration <= MAX_TIMER_SECONDS
        ):
            raise ValidationError(f"La durée de la question n°{index} doit être comprise entre 1 et {MAX_TIMER_SECONDS} secondes.")

        has_timer = question.get("has_timer", duration is not None)
        if type(has_timer) is not bool:
            raise ValidationError(f"has_timer doit être true ou false pour la question n°{index}.")
        if not has_timer and duration is not None:
            raise ValidationError(f"Activez le chronomètre de la question n°{index} ou laissez sa durée vide.")

        validated_questions.append({
            "text": text.strip(),
            "answer": answer.strip(),
            "choices": choices,
            "has_timer": has_timer,
            "time_limit_seconds": duration,
        })

    return OfficialListData(
        slug=slug,
        metadata=metadata,
        questions=validated_questions,
    )


@transaction.atomic
def import_official_list(
    *,
    data: OfficialListData,
    user,
) -> OfficialImportResult:
    """Create or update an official list without deleting questions."""

    if not user.is_active or not user.is_superuser:
        raise PermissionDenied(
            "Seuls les superutilisateurs peuvent "
            "importer des listes officielles."
        )

    question_list, list_created = (
        QuestionList.objects
        .select_for_update()
        .get_or_create(
            official_slug=data.slug,
            defaults={
                "owner": user,
                "is_official": True,
                **data.metadata,
            },
        )
    )

    if not question_list.is_official:
        raise ValidationError(
            "Cet identifiant est déjà utilisé "
            "par une liste non officielle."
        )

    if not question_list.is_active:
        raise ValidationError(
            "Cette liste est désactivée. "
            "Réactivez-la avant de l'importer."
        )

    # Update list metadata

    changed_fields = []

    if not list_created:
        for field, value in data.metadata.items():
            if getattr(question_list, field) != value:
                setattr(question_list, field, value)
                changed_fields.append(field)

    question_list.full_clean()

    if changed_fields:
        question_list.save(
            update_fields=[
                *changed_fields,
                "updated_at",
            ]
        )

    # Determine existing questions, including inactive questions.

    existing_questions = question_list.questions.all()

    existing_cards = {
        card_key(text, choices)
        for text, choices in existing_questions.values_list("text", "choices")
    }

    max_position = existing_questions.aggregate(
        maximum=Max("position"),
    )["maximum"]

    next_position = (
        max_position + 1
        if max_position is not None
        else 0
    )

    new_questions = []
    skipped_count = 0

    # Import new questions only

    for card in data.questions:
        normalized = card_key(card["text"], card.get("choices", []))

        if normalized in existing_cards:
            skipped_count += 1
            continue

        new_questions.append(
            Question(
                question_list=question_list,
                author=user,
                position=next_position,
                **card,
            )
        )

        existing_cards.add(normalized)
        next_position += 1

    Question.objects.bulk_create(
        new_questions,
        batch_size=500,
    )

    if new_questions:
        question_list.save(
            update_fields=["updated_at"],
        )

    return OfficialImportResult(
        question_list=question_list,
        list_created=list_created,
        questions_created=len(new_questions),
        questions_skipped=skipped_count,
    )
