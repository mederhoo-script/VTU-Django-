from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0008_customer_contact"),
    ]

    operations = [
        migrations.AlterField(
            model_name="platformconfiguration",
            name="billstack_auto_funding",
            field=models.BooleanField(
                default=True,
                help_text="Automatically provision the default bank account when a customer opens the funding page and has complete contact details.",
            ),
        ),
    ]
