from django.db import migrations, models


def preserve_timing_outcomes(apps, schema_editor):
    runs = apps.get_model("play", "ChallengeRun").objects.using(
        schema_editor.connection.alias
    )
    # Existing unfinished attempts used the original ten-second rule.
    runs.filter(tone_time__isnull=False).update(
        tone_speed_correct=models.Case(
            models.When(tone_time__lte=10, then=models.Value(True)),
            default=models.Value(False),
            output_field=models.BooleanField(),
        )
    )
    # Completed scores are authoritative, even if their recording has changed.
    for run in runs.filter(stage="completed", score__isnull=False).iterator():
        earned = run.score - int(bool(run.tone_correct)) - int(bool(run.action_correct))
        runs.filter(pk=run.pk).update(tone_speed_correct=earned == 1)


class Migration(migrations.Migration):
    dependencies = [("play", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="challengerun",
            name="tone_speed_correct",
            field=models.BooleanField(null=True),
        ),
        migrations.RunPython(preserve_timing_outcomes, migrations.RunPython.noop),
    ]
