
from django.db import transaction
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Question, QuestionList
from .serializers import QuestionSerializer


MAX_BULK_QUESTIONS = 200
MAX_QUESTION_LENGTH = 4000


def normalize_question(text: str) -> str:
    return " ".join(text.split()).casefold()


class BulkQuestionInputSerializer(serializers.Serializer):
    questions = serializers.ListField(
        child=serializers.CharField(
            max_length=MAX_QUESTION_LENGTH,
            trim_whitespace=True,
            allow_blank=False,
        ),
        min_length=1,
        max_length=MAX_BULK_QUESTIONS,
    )


class BulkQuestionResponseSerializer(serializers.Serializer):
    added_count = serializers.IntegerField()
    skipped_count = serializers.IntegerField()

    questions = QuestionSerializer(
        many=True,
    )


@extend_schema(
    tags=["Questions"],
    summary="Ajouter plusieurs questions",
    request=BulkQuestionInputSerializer,
    responses={
        200: BulkQuestionResponseSerializer,
        201: BulkQuestionResponseSerializer,
    },
)
class BulkQuestionView(APIView):
    permission_classes = [
        permissions.IsAuthenticated,
    ]

    @transaction.atomic
    def post(self, request, list_id):
        question_list = get_object_or_404(
            QuestionList.objects.select_for_update(),
            pk=list_id,
            is_active=True,
        )

        if not question_list.can_view(request.user):
            raise Http404

        if not question_list.can_contribute(request.user):
            raise PermissionDenied(
                "Vous ne pouvez pas ajouter de questions "
                "à cette liste."
            )

        input_serializer = BulkQuestionInputSerializer(
            data=request.data,
        )

        input_serializer.is_valid(
            raise_exception=True,
        )

        texts = input_serializer.validated_data["questions"]

        active_questions = question_list.questions.filter(
            is_active=True,
        )

        existing_texts = {
            normalize_question(text)
            for text in active_questions.values_list(
                "text",
                flat=True,
            )
        }

        max_position = question_list.questions.aggregate(
            maximum=Max("position"),
        )["maximum"]

        next_position = (
            max_position + 1
            if max_position is not None
            else 0
        )

        new_questions = []
        skipped_count = 0

        for text in texts:
            normalized = normalize_question(text)

            if normalized in existing_texts:
                skipped_count += 1
                continue

            new_questions.append(
                Question(
                    question_list=question_list,
                    author=request.user,
                    text=text,
                    position=next_position,
                )
            )

            existing_texts.add(normalized)
            next_position += 1

        Question.objects.bulk_create(
            new_questions,
            batch_size=200,
        )

        if new_questions:
            question_list.save(
                update_fields=["updated_at"],
            )

        output_serializer = BulkQuestionResponseSerializer(
            {
                "added_count": len(new_questions),
                "skipped_count": skipped_count,
                "questions": new_questions,
            },
            context={
                "request": request,
            },
        )

        return Response(
            output_serializer.data,
            status=(
                status.HTTP_201_CREATED
                if new_questions
                else status.HTTP_200_OK
            ),
        )
