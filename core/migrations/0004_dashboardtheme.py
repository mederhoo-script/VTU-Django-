from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0003_businessprofile")]

    operations = [
        migrations.AddField(
            model_name="businessprofile",
            name="dashboard_theme",
            field=models.CharField(
                choices=[("medersub", "MederSub-inspired"), ("modern", "Modern workspace")],
                default="medersub",
                max_length=20,
            ),
        ),
    ]
