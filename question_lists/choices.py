from django.core.exceptions import ValidationError

MAX_CHOICE_LENGTH = 300


def normalize_choices(value):
    """An empty array means no choices; otherwise exactly two distinct texts."""
    if not isinstance(value, list) or len(value) not in (0, 2):
        raise ValidationError("Indiquez deux choix ou une liste vide.")
    result = []
    for choice in value:
        if not isinstance(choice, str) or not choice.strip() or len(choice.strip()) > MAX_CHOICE_LENGTH:
            raise ValidationError(f"Chaque choix doit contenir entre 1 et {MAX_CHOICE_LENGTH} caractères.")
        result.append(choice.strip())
    if result and " ".join(result[0].split()).casefold() == " ".join(result[1].split()).casefold():
        raise ValidationError("Les deux choix doivent être différents.")
    return result
