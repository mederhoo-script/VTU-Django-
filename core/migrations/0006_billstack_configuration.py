from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0005_merge_owner_encryption_and_dashboardtheme"),
    ]

    operations = [
        migrations.AddField(
            model_name="platformconfiguration",
            name="encrypted_billstack_api_key",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="platformconfiguration",
            name="encrypted_billstack_webhook_secret",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="platformconfiguration",
            name="billstack_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="platformconfiguration",
            name="billstack_auto_funding",
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name="platformconfiguration",
            name="billstack_default_bank",
            field=models.CharField(
                choices=[
                    ("PROVIDUS", "Providus"),
                    ("9PSB", "9PSB"),
                    ("SAFEHAVEN", "SafeHaven"),
                    ("BANKLY", "Bankly"),
                    ("PALMPAY", "PalmPay"),
                ],
                default="PROVIDUS",
                max_length=20,
            ),
        ),
    ]
