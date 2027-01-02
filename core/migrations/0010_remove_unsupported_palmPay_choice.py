from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0009_billstack_auto_account_help"),
    ]

    operations = [
        migrations.AlterField(
            model_name="platformconfiguration",
            name="billstack_default_bank",
            field=models.CharField(
                choices=[
                    ("PROVIDUS", "Providus"),
                    ("9PSB", "9PSB"),
                    ("SAFEHAVEN", "SafeHaven"),
                    ("BANKLY", "Bankly"),
                ],
                default="PROVIDUS",
                max_length=20,
            ),
        ),
    ]
