from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from .crypto import encrypt_secret, encrypt_owner_secret, encryption_is_configured
from .models import PlatformConfiguration, Transaction, BusinessProfile


class PlatformConfigurationForm(forms.ModelForm):
    api_key = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False), help_text="Paste the MederSub v1 API key. It is encrypted before saving and never displayed again.")
    encryption_secret = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}), help_text="Choose any private phrase/code. It is encrypted before storage and never displayed again. Keep it safe; changing it requires re-entering the API key.")

    def clean_api_key(self):
        key = self.cleaned_data.get("api_key", "")
        if key and not key.startswith("ms_live_"):
            raise ValidationError("MederSub v1 API keys must begin with ms_live_.")
        if key and not (self.cleaned_data.get("encryption_secret") or encryption_is_configured()):
            raise ValidationError("Enter an owner encryption code below before saving API credentials.")
        return key

    class Meta:
        model = PlatformConfiguration
        fields = ("name", "api_base_url", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["api_key"].required = False

    def save(self, commit=True):
        obj = super().save(commit=False)
        key = self.cleaned_data.get("api_key")
        secret = self.cleaned_data.get("encryption_secret")
        if secret and obj.encrypted_api_key and not key:
            raise ValidationError("Re-enter the MederSub API key when changing the encryption code, so it can be encrypted with the new code.")
        if secret:
            import secrets
            obj.encryption_salt = secrets.token_hex(16)
            obj.encrypted_encryption_secret = encrypt_owner_secret(secret)
        if key:
            if secret:
                obj.encrypted_api_key = encrypt_secret(key, secret=secret, salt=obj.encryption_salt)
            else:
                obj.encrypted_api_key = encrypt_secret(key)
        if commit:
            obj.save()
        return obj


@admin.register(PlatformConfiguration)
class PlatformConfigurationAdmin(admin.ModelAdmin):
    form = PlatformConfigurationForm
    list_display = ("name", "api_base_url", "is_active", "updated_at")
    fields = ("name", "api_base_url", "is_active", "encryption_secret", "api_key", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not PlatformConfiguration.objects.exists()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "service", "amount", "status", "created_at")
    list_filter = ("status", "service", "created_at")
    search_fields = ("reference", "provider_reference", "user__username")
    readonly_fields = ("user", "reference", "service", "description", "amount", "status", "provider_reference", "response_data", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ("business_name", "dashboard_theme", "support_phone", "support_email", "updated_at")
    fields = ("business_name", "tagline", "dashboard_theme", "logo_url", "support_phone", "support_whatsapp", "support_email", "primary_color", "secondary_color", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not BusinessProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
