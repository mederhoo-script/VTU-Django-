from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0002_setupguard")]
    operations = [
        migrations.CreateModel(
            name="BusinessProfile",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ("business_name", models.CharField(default="My VTU Business", max_length=80)),
                ("tagline", models.CharField(default="Fast, reliable airtime and data", max_length=160)),
                ("logo_url", models.URLField(blank=True)),
                ("support_phone", models.CharField(blank=True, max_length=24)),
                ("support_whatsapp", models.CharField(blank=True, max_length=24)),
                ("support_email", models.EmailField(blank=True, max_length=254)),
                ("primary_color", models.CharField(default="#f20b70", max_length=7)),
                ("secondary_color", models.CharField(default="#4169e1", max_length=7)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Business branding",
                "verbose_name_plural": "Business branding",
            },
        ),
    ]
