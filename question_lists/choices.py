from django.core.exceptions import ValidationError

MAX_CHOICE_LENGTH = 300


def normalize_choices(value):
    """An empty array means no choices; otherwise two or four distinct texts."""
    if not isinstance(value, list) or len(value) not in (0, 2, 4):
        raise ValidationError("Indiquez deux ou quatre choix, ou une liste vide.")
    result = []
    for choice in value:
        if not isinstance(choice, str) or not choice.strip() or len(choice.strip()) > MAX_CHOICE_LENGTH:
            raise ValidationError(f"Chaque choix doit contenir entre 1 et {MAX_CHOICE_LENGTH} caractères.")
        result.append(choice.strip())
    if len({" ".join(choice.split()).casefold() for choice in result}) != len(result):
        raise ValidationError("Les choix doivent être différents.")
    return result
