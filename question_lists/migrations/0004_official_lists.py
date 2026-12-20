
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("question_lists", "0003_explorationquestion"),
    ]

    operations = [
        migrations.AddField(
            model_name="questionlist",
            name="is_official",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="questionlist",
            name="official_slug",
            field=models.SlugField(
                max_length=100,
                unique=True,
                null=True,
                blank=True,
            ),
        ),
        migrations.AddField(
            model_name="questionlist",
            name="show_on_home",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="questionlist",
            name="display_order",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="questionlist",
            name="color",
            field=models.CharField(
                max_length=20,
                choices=[
                    ("blue", "Bleu"),
                    ("green", "Vert"),
                    ("yellow", "Jaune"),
                    ("red", "Corail"),
                    ("purple", "Violet"),
                    ("orange", "Orange"),
                ],
                default="blue",
            ),
        ),
        migrations.AddField(
            model_name="questionlist",
            name="icon",
            field=models.CharField(
                max_length=30,
                choices=[
                    ("gamepad-2", "Manette"),
                    ("split", "Choix"),
                    ("hand", "Main"),
                    ("users", "Groupe"),
                    ("flame", "Flamme"),
                    ("messages-square", "Discussion"),
                    ("heart-handshake", "Amitié"),
                    ("message-circle", "Question"),
                    ("brain", "Réflexion"),
                    ("sparkles", "Étoiles"),
                ],
                default="gamepad-2",
            ),
        ),
    ]
