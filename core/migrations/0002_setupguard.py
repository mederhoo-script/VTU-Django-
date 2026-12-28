from django.db import migrations, models


def create_setup_guard(apps, schema_editor):
    SetupGuard = apps.get_model("core", "SetupGuard")
    SetupGuard.objects.get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="SetupGuard",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
            ],
            options={
                "verbose_name": "Initial setup lock",
                "verbose_name_plural": "Initial setup lock",
            },
        ),
        migrations.RunPython(create_setup_guard, migrations.RunPython.noop),
    ]
