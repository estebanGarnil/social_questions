from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("question_lists", "0009_extended_list_colors")]

    operations = [
        migrations.AlterField(
            model_name="questionlist",
            name="icon",
            field=models.CharField(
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
                    ("list-ordered", "Liste ordonnée"),
                    ("ruler", "Règle"),
                    ("flag", "Drapeau"),
                    ("link", "Chaîne"),
                    ("trending-up", "Enchère"),
                    ("message-circle-x", "Mauvaise réponse"),
                    ("arrow-down-up", "Ordre"),
                ],
                default="gamepad-2",
                max_length=30,
            ),
        ),
    ]
