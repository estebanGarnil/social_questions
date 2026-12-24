"""Stable content fingerprints shared by the audit patch protocol."""
import hashlib
import json

CARD_FIELDS = (
    "id", "position", "text", "choices", "answer", "has_timer",
    "time_limit_seconds", "has_image", "is_active",
)
LIST_FIELDS = ("id", "slug", "is_active", "default_time_limit_seconds")
EDITABLE = frozenset({
    "text", "choices", "answer", "has_timer", "time_limit_seconds",
    "is_active",
})


def fingerprint(item):
    """Fingerprint an exported list, independently of JSON formatting."""
    content = {field: item[field] for field in LIST_FIELDS}
    content["questions"] = sorted(
        ({field: question[field] for field in CARD_FIELDS}
         for question in item["questions"]),
        key=lambda question: question["id"],
    )
    raw = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def card_key(card):
    def norm(text):
        return " ".join(text.split()).casefold().replace("’", "'")

    return norm(card["text"]), tuple(sorted(norm(c) for c in card["choices"]))
