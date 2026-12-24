from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("question_lists", "0008_question_choices")]

    operations = [
        migrations.AlterField(
            model_name="questionlist",
            name="color",
            field=models.CharField(
                choices=[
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
                ],
                default="blue",
                max_length=20,
            ),
        ),
    ]
