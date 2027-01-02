from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from .crypto import encrypt_secret, encrypt_owner_secret, encryption_is_configured
from .models import PlatformConfiguration, Transaction, BusinessProfile, Wallet, WalletLedger, BillStackVirtualAccount


class PlatformConfigurationForm(forms.ModelForm):
    encryption_secret = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}), help_text="Choose a private phrase/code. It is encrypted before storage and never displayed again.")
    api_key = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False), help_text="MederSub v1 API key. Leave blank to keep the saved key.")
    billstack_api_key = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False), help_text="BillStack API key. Leave blank to keep the saved key.")
    billstack_webhook_secret = forms.CharField(required=False, strip=True, widget=forms.PasswordInput(render_value=False), help_text="BillStack webhook signing secret. Leave blank to keep the saved secret.")

    class Meta:
        model = PlatformConfiguration
        fields = ("name", "api_base_url", "billstack_enabled", "billstack_auto_funding", "billstack_default_bank", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["billstack_default_bank"].required = False
        if not self.is_bound:
            self.fields["billstack_default_bank"].initial = self.instance.billstack_default_bank or "PROVIDUS"

    def clean_billstack_default_bank(self):
        return self.cleaned_data.get("billstack_default_bank") or "PROVIDUS"

    def clean_api_key(self):
        key = self.cleaned_data.get("api_key", "")
        if key and not key.startswith("ms_live_"):
            raise ValidationError("MederSub v1 API keys must begin with ms_live_.")
        if key and not (self.cleaned_data.get("encryption_secret") or encryption_is_configured()):
            raise ValidationError("Enter an owner encryption code before saving API credentials.")
        return key

    def clean(self):
        cleaned = super().clean()
        if (cleaned.get("billstack_api_key") or cleaned.get("billstack_webhook_secret")) and not (
            cleaned.get("encryption_secret") or encryption_is_configured()
        ):
            raise ValidationError("Set an owner encryption code before saving BillStack credentials.")
        if cleaned.get("billstack_enabled") and not (
            cleaned.get("billstack_api_key") or (self.instance.pk and self.instance.encrypted_billstack_api_key)
        ):
            raise ValidationError("Save the BillStack API key before enabling BillStack funding.")
        if cleaned.get("encryption_secret") and self.instance.pk:
            required = (
                ("api_key", self.instance.encrypted_api_key),
                ("billstack_api_key", self.instance.encrypted_billstack_api_key),
                ("billstack_webhook_secret", self.instance.encrypted_billstack_webhook_secret),
            )
            missing = [field for field, stored in required if stored and not cleaned.get(field)]
            if missing:
                raise ValidationError(
                    "When changing the encryption code, re-enter every configured secret so all credentials can be re-encrypted."
                )
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        key = self.cleaned_data.get("api_key")
        secret = self.cleaned_data.get("encryption_secret")
        billstack_key = self.cleaned_data.get("billstack_api_key")
        webhook_secret = self.cleaned_data.get("billstack_webhook_secret")
        if secret:
            import secrets
            obj.encryption_salt = secrets.token_hex(16)
            obj.encrypted_encryption_secret = encrypt_owner_secret(secret)
        if key:
            obj.encrypted_api_key = encrypt_secret(key, secret=secret, salt=obj.encryption_salt) if secret else encrypt_secret(key)
        if billstack_key:
            obj.encrypted_billstack_api_key = encrypt_secret(billstack_key, secret=secret, salt=obj.encryption_salt) if secret else encrypt_secret(billstack_key)
        if webhook_secret:
            obj.encrypted_billstack_webhook_secret = encrypt_secret(webhook_secret, secret=secret, salt=obj.encryption_salt) if secret else encrypt_secret(webhook_secret)
        if commit:
            obj.save()
        return obj


@admin.register(PlatformConfiguration)
class PlatformConfigurationAdmin(admin.ModelAdmin):
    form = PlatformConfigurationForm
    list_display = ("name", "api_base_url", "billstack_enabled", "billstack_default_bank", "is_active", "updated_at")
    fields = (
        "name", "api_base_url", "is_active", "encryption_secret", "api_key",
        "billstack_enabled", "billstack_auto_funding", "billstack_default_bank",
        "billstack_api_key", "billstack_webhook_secret", "updated_at",
    )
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



@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "balance", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WalletLedger)
class WalletLedgerAdmin(admin.ModelAdmin):
    list_display = ("reference", "wallet", "entry_type", "amount", "balance_after", "created_at")
    list_filter = ("entry_type", "created_at")
    search_fields = ("reference", "wallet__user__username", "wallet__user__email")
    readonly_fields = ("wallet", "reference", "entry_type", "amount", "balance_after", "description", "metadata", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BillStackVirtualAccount)
class BillStackVirtualAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "bank_name", "account_number", "status", "created_at")
    list_filter = ("status", "bank_code")
    search_fields = ("user__username", "user__email", "account_number", "merchant_reference")
    readonly_fields = ("user", "merchant_reference", "account_number", "account_name", "bank_name", "bank_code", "status", "raw_response", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
