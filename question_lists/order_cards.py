"""Lossless conversion of legacy labelled ordering cards."""
import re

from .choices import normalize_choices


def validate_order_answer(choices, answer):
    """Require each label once, matching its text, while preserving any note."""
    first_line = answer.split("\n", 1)[0]
    parts = first_line.split(" → ")
    if len(parts) != 4:
        raise ValueError("La réponse doit contenir quatre éléments ordonnés.")
    labels = []
    for part in parts:
        match = re.fullmatch(r"([A-D])\. (.+)", part)
        if not match:
            raise ValueError("Étiquette de réponse invalide.")
        label, value = match.groups()
        if choices[ord(label) - ord("A")] != value:
            raise ValueError("La réponse ne correspond pas au choix " + label)
        labels.append(label)
    if set(labels) != set("ABCD"):
        raise ValueError("Les quatre étiquettes doivent apparaître une fois.")


def split_order_card(text, answer):
    """Extract the prompt and the four options without changing the answer."""
    prompt, separator, raw = text.rpartition("\n")
    if not separator or not prompt.strip():
        raise ValueError("Énoncé ou ligne de choix manquante.")
    match = re.fullmatch(r"A\. (.+?) • B\. (.+?) • C\. (.+?) • D\. (.+)", raw)
    if not match:
        raise ValueError("Format A/B/C/D non reconnu.")
    choices = normalize_choices(list(match.groups()))
    validate_order_answer(choices, answer)
    return prompt, choices
