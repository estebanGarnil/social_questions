from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("question_lists", "0007_nullable_content_attribution")]
    operations = [
        migrations.AddField(
            model_name="question",
            name="choices",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
