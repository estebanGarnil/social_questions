
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response

from .serializers import QuestionListSerializer
from .views import public_lists_with_metrics


class CatalogQuestionListSerializer(QuestionListSerializer):
    class Meta(QuestionListSerializer.Meta):
        fields = QuestionListSerializer.Meta.fields + (
            "is_official",
            "color",
            "icon",
            "display_order",
        )

        read_only_fields = (
            QuestionListSerializer.Meta.read_only_fields
            + (
                "is_official",
                "color",
                "icon",
                "display_order",
            )
        )


class CatalogSerializer(serializers.Serializer):
    official_lists = CatalogQuestionListSerializer(
        many=True,
    )

    community_lists = CatalogQuestionListSerializer(
        many=True,
    )


@extend_schema(
    tags=["Découverte"],
    summary="Consulter le catalogue des listes de questions",
    responses={200: CatalogSerializer},
)
class CatalogView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CatalogSerializer

    def get(self, request):
        public_lists = public_lists_with_metrics()

        official_lists = public_lists.filter(
            is_official=True,
            show_on_home=True,
        ).order_by(
            "display_order",
            "name",
        )

        community_lists = public_lists.filter(
            is_official=False,
        ).order_by(
            "-visitor_count",
            "-subscriber_count",
            "-created_at",
        )[:12]

        serializer = self.get_serializer(
            {
                "official_lists": official_lists,
                "community_lists": community_lists,
            }
        )

        return Response(serializer.data)
