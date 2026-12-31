import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.conf import settings
from django.core.exceptions import ValidationError

from .crypto import encrypt_secret
from .models import BusinessProfile, PlatformConfiguration


class BusinessProfileForm(forms.ModelForm):
    api_key = forms.CharField(
        required=False,
        strip=True,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Optional for now. Your MederSub v1 key is encrypted before storage.",
    )

    class Meta:
        model = BusinessProfile
        fields = (
            "business_name", "tagline", "logo_url", "support_phone",
            "support_whatsapp", "support_email", "primary_color", "secondary_color",
            "dashboard_theme",
        )
        widgets = {
            "business_name": forms.TextInput(attrs={"placeholder": "e.g. BrightTopup"}),
            "tagline": forms.TextInput(attrs={"placeholder": "Your business promise"}),
            "logo_url": forms.URLInput(attrs={"placeholder": "https://example.com/logo.png"}),
            "support_phone": forms.TextInput(attrs={"placeholder": "+234..."}),
            "support_whatsapp": forms.TextInput(attrs={"placeholder": "+234..."}),
            "support_email": forms.EmailInput(attrs={"placeholder": "support@example.com"}),
            "primary_color": forms.TextInput(attrs={"type": "color"}),
            "secondary_color": forms.TextInput(attrs={"type": "color"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Keep older integrations and existing form submissions backward-compatible.
        self.fields["dashboard_theme"].required = False

    def clean_dashboard_theme(self):
        return self.cleaned_data.get("dashboard_theme") or (
            self.instance.dashboard_theme or BusinessProfile.DashboardTheme.MEDERSUB
        )

    def clean_primary_color(self):
        value = self.cleaned_data["primary_color"]
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValidationError("Choose a valid six-digit hex colour.")
        return value

    def clean_secondary_color(self):
        value = self.cleaned_data["secondary_color"]
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValidationError("Choose a valid six-digit hex colour.")
        return value

    def clean_api_key(self):
        key = self.cleaned_data.get("api_key", "")
        if key and not key.startswith("ms_live_"):
            raise ValidationError("MederSub v1 API keys begin with ms_live_.")
        if key and not settings.FIELD_ENCRYPTION_KEY:
            raise ValidationError("API key encryption is not configured on this deployment.")
        return key

    def save_api_key(self):
        key = self.cleaned_data.get("api_key", "")
        if not key:
            return
        config = PlatformConfiguration.objects.first() or PlatformConfiguration()
        config.encrypted_api_key = encrypt_secret(key)
        config.api_base_url = "https://medersub.vercel.app/api/v1"
        config.is_active = True
        config.save()


class CustomerProfileForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ("first_name", "last_name", "email")
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }


class CustomerRegistrationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("first_name", "last_name", "email", "username")
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name", "placeholder": "Your first name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name", "placeholder": "Your last name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
            "username": forms.TextInput(attrs={"autocomplete": "username", "placeholder": "Choose a username"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = False
        self.fields["last_name"].required = False
        self.fields["email"].required = False
        self.fields["email"].label = "Email address (optional)"
        self.fields["username"].help_text = "Use a username you can easily remember."
        self.fields["password1"].widget.attrs.update({"autocomplete": "new-password", "placeholder": "Create a strong password"})
        self.fields["password2"].widget.attrs.update({"autocomplete": "new-password", "placeholder": "Enter your password again"})
