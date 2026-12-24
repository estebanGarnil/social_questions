"""Public, anonymous snapshot for offline play (the only API data cached)."""
from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalog import CatalogSerializer, CatalogQuestionListSerializer
from .game import GameSerializer
from .models import Question
from .views import public_lists_with_metrics


class OfflinePackSerializer(serializers.Serializer):
    version = serializers.IntegerField()
    catalog = CatalogSerializer()
    games = GameSerializer(many=True)


@extend_schema(
    tags=["Découverte"],
    summary="Télécharger les classiques publics jouables hors connexion",
    responses={200: OfflinePackSerializer},
)
class OfflinePackView(APIView):
    # This route must never use a logged-in user's privileges or session.
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        lists = public_lists_with_metrics().filter(
            visibility="public", is_active=True,
            is_official=True, show_on_home=True,
        ).order_by("display_order", "name").prefetch_related(
            Prefetch(
                "questions",
                queryset=Question.objects.filter(is_active=True)
                .select_related("question_list")
                .order_by("position", "created_at", "id"),
                to_attr="offline_questions",
            )
        )

        catalog = []
        games = []
        for item in lists:
            questions = item.offline_questions
            # Version 1 intentionally supports complete text-only lists.
            # Do not silently drop questions containing images.
            if not questions or any(q.image for q in questions):
                continue

            # No request context -> never serialize personalized fields.
            card = dict(CatalogQuestionListSerializer(item).data)
            card["owner"] = None
            card["question_count"] = len(questions)
            catalog.append(card)

            games.append(GameSerializer({
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "color": item.color,
                "is_official": True,
                "questions": questions,
            }).data)

        response = Response({
            "version": 1,
            "catalog": {"official_lists": catalog, "community_lists": []},
            "games": games,
        })
        # Only the frontend's explicitly scoped offline pack is persisted.
        response["Cache-Control"] = "no-store"
        return response
