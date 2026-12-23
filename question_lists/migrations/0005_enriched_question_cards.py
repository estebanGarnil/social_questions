from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("question_lists", "0004_official_lists"),
    ]

    operations = [
        migrations.AddField(
            model_name="questionlist",
            name="default_time_limit_seconds",
            field=models.PositiveIntegerField(
                default=10,
                validators=[MinValueValidator(1), MaxValueValidator(3600)],
            ),
        ),
        migrations.AddField(
            model_name="question",
            name="answer",
            field=models.TextField(blank=True, default="", max_length=4000),
        ),
        migrations.AddField(
            model_name="question",
            name="has_timer",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="question",
            name="time_limit_seconds",
            field=models.PositiveIntegerField(
                null=True,
                blank=True,
                validators=[MinValueValidator(1), MaxValueValidator(3600)],
            ),
        ),
    ]
