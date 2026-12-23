
from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse

from .models import (
    Collaboration,
    Exploration,
    Question,
    QuestionList,
    QuestionView,
    Subscription,
)
from .official_import import (
    import_official_list,
    parse_official_list,
)


class OfficialListImportForm(forms.Form):
    file = forms.FileField(
        label="Fichier JSON",
        help_text=(
            "Sélectionnez un fichier JSON encodé en UTF-8. "
            "Taille maximale : 2 Mo."
        ),
        widget=forms.ClearableFileInput(
            attrs={"accept": ".json,application/json"},
        ),
    )

    def clean_file(self):
        uploaded_file = self.cleaned_data["file"]

        return parse_official_list(uploaded_file)


@admin.register(QuestionList)
class QuestionListAdmin(admin.ModelAdmin):
    change_list_template = (
        "admin/question_lists/questionlist/change_list.html"
    )

    list_display = (
        "name",
        "owner",
        "is_official",
        "show_on_home",
        "visibility",
        "display_order",
        "color",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_official",
        "show_on_home",
        "visibility",
        "is_active",
        "color",
    )

    search_fields = (
        "name",
        "description",
        "official_slug",
        "owner__email",
    )

    fieldsets = (
        (
            "Informations générales",
            {
                "fields": (
                    "owner",
                    "name",
                    "description",
                    "visibility",
                    "default_time_limit_seconds",
                )
            },
        ),
        (
            "Configuration officielle",
            {
                "fields": (
                    "is_official",
                    "official_slug",
                    "show_on_home",
                    "display_order",
                    "color",
                    "icon",
                )
            },
        ),
        (
            "État de la liste",
            {
                "fields": (
                    "is_active",
                    "deleted_at",
                )
            },
        ),
    )

    def get_readonly_fields(self, request, obj=None):
        if not request.user.is_superuser:
            return (
                "is_official",
                "official_slug",
                "show_on_home",
                "display_order",
                "color",
                "icon",
            )

        if obj and obj.official_slug:
            return ("official_slug",)

        return ()

    def get_urls(self):
        custom_urls = [
            path(
                "import-json/",
                self.admin_site.admin_view(
                    self.import_json_view
                ),
                name=(
                    "question_lists_questionlist_import_json"
                ),
            ),
        ]

        return custom_urls + super().get_urls()

    def import_json_view(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied

        if request.method == "POST":
            form = OfficialListImportForm(
                request.POST,
                request.FILES,
            )

            if form.is_valid():
                try:
                    result = import_official_list(
                        data=form.cleaned_data["file"],
                        user=request.user,
                    )

                except ValidationError as error:
                    form.add_error("file", error)

                else:
                    action = (
                        "créée"
                        if result.list_created
                        else "mise à jour"
                    )

                    self.message_user(
                        request,
                        (
                            f'Liste "{result.question_list.name}" '
                            f"{action}. "
                            f"{result.questions_created} "
                            "question(s) ajoutée(s), "
                            f"{result.questions_skipped} "
                            "question(s) ignorée(s)."
                        ),
                        level=messages.SUCCESS,
                    )

                    change_url = reverse(
                        "admin:question_lists_questionlist_change",
                        args=[result.question_list.pk],
                    )

                    return redirect(change_url)

        else:
            form = OfficialListImportForm()

        context = {
            **self.admin_site.each_context(request),
            "title": "Importer une liste officielle",
            "opts": self.model._meta,
            "form": form,
        }

        return TemplateResponse(
            request,
            "admin/question_lists/questionlist/import_json.html",
            context,
        )


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "short_text",
        "has_timer",
        "time_limit_seconds",
        "question_list",
        "author",
        "is_active",
    )

    list_filter = ("is_active", "has_timer")

    search_fields = (
        "text",
        "question_list__name",
        "author__email",
    )

    @admin.display(description="Question")
    def short_text(self, obj: Question) -> str:
        return obj.text[:80]


admin.site.register(Collaboration)
admin.site.register(Subscription)
admin.site.register(Exploration)
admin.site.register(QuestionView)
