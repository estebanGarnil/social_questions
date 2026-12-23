from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("question_lists", "0005_enriched_question_cards")]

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
                ],
                default="blue",
                max_length=20,
            ),
        ),
    ]
