import json

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.test import SimpleTestCase

from .models import QuestionList
from .official_import import parse_official_list


class ListColorTests(SimpleTestCase):
    expected_colors = [
        ("blue", "Bleu"),
        ("green", "Vert"),
        ("yellow", "Jaune"),
        ("red", "Corail"),
        ("scarlet", "Rouge vif"),
        ("purple", "Violet"),
        ("orange", "Orange"),
        ("turquoise", "Turquoise"),
        ("indigo", "Indigo"),
        ("pink", "Rose"),
        ("lemon", "Citron"),
        ("pistachio", "Pistache"),
        ("tangerine", "Mandarine"),
        ("mauve", "Mauve"),
        ("slate", "Bleu ardoise"),
        ("sand", "Sable"),
    ]

    def parse_color(self, color):
        payload = {
            "slug": "palette-test",
            "name": "Palette test",
            "color": color,
            "questions": ["Question de test"],
        }
        upload = SimpleUploadedFile(
            "palette.json",
            json.dumps(payload).encode("utf-8"),
            content_type="application/json",
        )
        return parse_official_list(upload)

    def test_all_colors_are_available(self):
        self.assertEqual(list(QuestionList.Color.choices), self.expected_colors)
        self.assertEqual(QuestionList._meta.get_field("color").default, "blue")

    def test_import_accepts_every_color(self):
        for color, _label in self.expected_colors:
            with self.subTest(color=color):
                self.assertEqual(self.parse_color(color).metadata["color"], color)

    def test_unknown_color_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.parse_color("#79DCCB")

    def test_model_form_exposes_all_colors(self):
        form_class = modelform_factory(QuestionList, fields=["color"])
        choices = [
            (value, label)
            for value, label in form_class().fields["color"].choices
            if value
        ]
        self.assertEqual(choices, self.expected_colors)
