"""Account portability and erasure for Dancefloor."""

import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, ValidationError
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from question_lists.models import (
    Collaboration, Exploration, Question, QuestionList, QuestionView, Subscription,
)
from .models import UserFollow

logger = logging.getLogger(__name__)
User = get_user_model()


def export_account(user):
    """Export the caller's own profile, content and relationships, not secrets.

    Images are listed by storage name. Media copies, server logs and other
    evidence outside the database can be requested directly from the operator.
    Other people's question texts, contact addresses and tokens are excluded.
    """
    return {
        "format_version": 1,
        "exported_at": timezone.now(),
        "account": {
            "id": user.pk,
            "email": user.email,
            "display_name": user.display_name,
            "date_joined": user.date_joined,
            "last_login": user.last_login,
        },
        "owned_lists": list(QuestionList.objects.filter(owner=user).values(
            "id", "name", "description", "visibility", "default_time_limit_seconds",
            "color", "icon", "is_official", "is_active", "created_at", "updated_at", "deleted_at",
        )),
        "authored_questions": list(Question.objects.filter(author=user).values(
            "id", "question_list_id", "text", "answer", "choices", "has_timer", "time_limit_seconds",
            "image", "position", "is_active", "created_at", "updated_at", "deleted_at",
        )),
        "collaborations": list(Collaboration.objects.filter(user=user).values(
            "question_list_id", "role", "created_at", "updated_at",
        )),
        "subscriptions": list(Subscription.objects.filter(user=user).values(
            "question_list_id", "notifications_enabled", "created_at", "updated_at",
        )),
        "following": list(UserFollow.objects.filter(follower=user).values(
            "followed_id", "created_at",
        )),
        "followers": list(UserFollow.objects.filter(followed=user).values(
            "follower_id", "created_at",
        )),
        "explorations": list(Exploration.objects.filter(user=user).values(
            "id", "question_list_id", "status", "completed_at", "question_count_at_completion",
            "cycle_id", "question_limit", "list_completed", "created_at", "updated_at",
        )),
        "question_views": list(QuestionView.objects.filter(exploration__user=user).values(
            "id", "exploration_id", "question_id", "shown_at",
        )),
    }


def _remove_unreferenced_media(names):
    storage = Question._meta.get_field("image").storage
    for name in names:
        if not name:
            continue
        try:
            if not Question.objects.filter(image=name).exists():
                storage.delete(name)
        except Exception:
            # The database transaction has already committed. Do not report
            # account deletion as failed; record a storage cleanup incident.
            logger.exception("Account erasure: uploaded media cleanup failed")


@transaction.atomic
def delete_account(*, user_id, password):
    """Remove a normal user and detach surviving public contributions.

    Null attribution is intentional: no fake account and no original user ID
    are retained on the surviving rows. Text/media may still identify authors;
    a separate content erasure request can address such cases.
    """
    user = User.objects.select_for_update().filter(pk=user_id, is_active=True).first()
    if user is None:
        raise AuthenticationFailed("Ce compte n’est plus disponible.")

    if user.is_staff or user.is_superuser:
        raise PermissionDenied("Les comptes administrateurs doivent être traités par l’administration.")

    if not user.check_password(password):
        raise ValidationError({"password": ["Mot de passe incorrect."]})

    owned = list(QuestionList.objects.select_for_update().filter(owner=user))
    if any(item.is_official for item in owned):
        raise PermissionDenied("Ce compte possède une liste officielle. Contacte l’administration avant sa suppression.")

    # Already soft-deleted lists must not be made available again.
    retained_ids = [
        item.pk for item in owned
        if item.is_active and item.visibility == QuestionList.Visibility.PUBLIC
    ]
    removed_ids = [item.pk for item in owned if item.pk not in retained_ids]
    deleted_questions = Question.objects.filter(question_list_id__in=removed_ids)
    image_names = set(deleted_questions.exclude(image="").exclude(image__isnull=True).values_list("image", flat=True))

    # QuestionView.question uses PROTECT, including on views by other users.
    # Remove views for the private/deleted lists before cascading deletion.
    QuestionView.objects.filter(question__question_list_id__in=removed_ids).delete()
    QuestionList.objects.filter(pk__in=removed_ids).delete()

    # Keep active public lists readable and all surviving collaborative
    # questions, without retaining an owner/author link to the deleted user.
    QuestionList.objects.filter(pk__in=retained_ids).update(owner=None)
    Question.objects.filter(author=user).update(author=None)

    # Token blacklist rows may otherwise keep an outstanding token with a
    # nullable user reference. Tokens for a deleted user cannot authenticate.
    OutstandingToken.objects.filter(user=user).delete()

    # All remaining account relations are CASCADE (follows, subscriptions,
    # collaborations, explorations and their views, auth M2M, etc.).
    user.delete()

    # Django does not remove FileField media when deleting database rows.
    # Only delete media after the DB transaction succeeds, and never delete
    # a path still referenced by another question.
    transaction.on_commit(lambda: _remove_unreferenced_media(image_names))
