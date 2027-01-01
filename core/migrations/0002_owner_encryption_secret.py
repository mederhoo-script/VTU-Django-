from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="platformconfiguration",
            name="encrypted_encryption_secret",
            field=models.TextField(blank=True, help_text="Owner-provided encryption phrase, encrypted using the Django server secret."),
        ),
        migrations.AddField(
            model_name="platformconfiguration",
            name="encryption_salt",
            field=models.CharField(blank=True, max_length=64),
        ),
    ]
