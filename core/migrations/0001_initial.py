from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name="PlatformConfiguration",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("name",models.CharField(default="MederSub v1",max_length=80)),
            ("encrypted_api_key",models.TextField(blank=True)),
            ("api_base_url",models.URLField(default="https://medersub.vercel.app/api/v1")),
            ("is_active",models.BooleanField(default=True)),
            ("updated_at",models.DateTimeField(auto_now=True)),
        ],options={"verbose_name":"MederSub v1 connection","verbose_name_plural":"MederSub v1 connection"}),
        migrations.CreateModel(name="Transaction",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.CharField(max_length=120,unique=True)),
            ("service",models.CharField(max_length=40)),
            ("description",models.CharField(blank=True,max_length=180)),
            ("amount",models.DecimalField(decimal_places=2,max_digits=12)),
            ("status",models.CharField(choices=[("pending","Pending"),("success","Successful"),("failed","Failed")],default="pending",max_length=12)),
            ("provider_reference",models.CharField(blank=True,max_length=120)),
            ("response_data",models.JSONField(blank=True,default=dict)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("updated_at",models.DateTimeField(auto_now=True)),
            ("user",models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name="vtu_transactions",to=settings.AUTH_USER_MODEL)),
        ],options={"ordering":["-created_at"]}),
    ]
