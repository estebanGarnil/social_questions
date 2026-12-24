
from django.shortcuts import get_object_or_404

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Question
from .selectors import accessible_question_lists


class GameQuestionSerializer(serializers.ModelSerializer):
    effective_time_limit_seconds = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Question

        fields = (
            "id",
            "text",
            "answer",
            "choices",
            "has_timer",
            "time_limit_seconds",
            "effective_time_limit_seconds",
            "image",
        )

        read_only_fields = fields


class GameSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    color = serializers.CharField()
    is_official = serializers.BooleanField()

    questions = GameQuestionSerializer(
        many=True,
    )


@extend_schema(
    tags=["Questions"],
    summary="Charger une liste pour jouer",
    description=(
        "Charge les questions actives d'une liste accessible. "
        "Ne nécessite pas de compte pour les listes publiques "
        "et ne crée aucun historique de jeu."
    ),
    responses={200: GameSerializer},
)
class GameView(APIView):
    permission_classes = [
        permissions.AllowAny,
    ]

    def get(self, request, list_id):
        question_list = get_object_or_404(
            accessible_question_lists(request.user),
            pk=list_id,
        )

        questions = (
            question_list.questions
            .filter(is_active=True)
            .select_related("question_list")
            .order_by("position", "created_at", "id")
        )

        serializer = GameSerializer(
            {
                "id": question_list.id,
                "name": question_list.name,
                "description": question_list.description,
                "color": question_list.color,
                "is_official": question_list.is_official,
                "questions": questions,
            },
            context={
                "request": request,
            },
        )

        response = Response(serializer.data)

        response["Cache-Control"] = "private, no-store"

        return response
