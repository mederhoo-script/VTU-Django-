import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .crypto import encrypt_secret, encryption_is_configured
from .demo_provider import DATA_PLANS, NETWORKS
from .models import BusinessProfile, PlatformConfiguration, CustomerContact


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
        if key and not encryption_is_configured():
            raise ValidationError("Set an owner encryption code in Django admin before saving the MederSub API key.")
        return key

    def save_api_key(self):
        key = self.cleaned_data.get("api_key", "")
        if not key:
            return
        config = PlatformConfiguration.objects.first() or PlatformConfiguration()
        config.encrypted_api_key = encrypt_secret(key)
        config.api_base_url = config.api_base_url or "https://medersub.vercel.app/api/v1"
        config.is_active = True
        config.save()


class CustomerProfileForm(forms.ModelForm):
    phone_number = forms.CharField(
        label="Phone number",
        required=False,
        max_length=20,
        widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel", "placeholder": "08012345678"}),
    )

    class Meta:
        model = get_user_model()
        fields = ("first_name", "last_name", "email")
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        contact = CustomerContact.objects.filter(user=self.instance).first()
        self.fields["phone_number"].initial = contact.phone_number if contact else ""

    def clean_phone_number(self):
        number = re.sub(r"[\s-]", "", self.cleaned_data.get("phone_number", ""))
        if number and not re.fullmatch(r"(?:0\d{10}|\+?234\d{10})", number):
            raise ValidationError("Enter an 11-digit Nigerian number or a number beginning with +234.")
        return number

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            CustomerContact.objects.update_or_create(
                user=user,
                defaults={"phone_number": self.cleaned_data.get("phone_number", "")},
            )
        return user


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


class PurchaseForm(forms.Form):
    network = forms.ChoiceField(
        choices=NETWORKS,
        widget=forms.RadioSelect(attrs={"class": "purchase-network-options"}),
    )
    phone_number = forms.CharField(
        label="Phone number",
        max_length=20,
        widget=forms.TextInput(attrs={
            "autocomplete": "tel",
            "inputmode": "tel",
            "placeholder": "08012345678",
        }),
    )

    def clean_phone_number(self):
        number = re.sub(r"[\s-]", "", self.cleaned_data["phone_number"])
        if not re.fullmatch(r"(?:0\d{10}|\+?234\d{10})", number):
            raise ValidationError(
                "Enter an 11-digit Nigerian number or a number beginning with +234."
            )
        return number


class AirtimePurchaseForm(PurchaseForm):
    amount = forms.DecimalField(
        label="Amount (₦)",
        min_value=50,
        max_value=50000,
        decimal_places=2,
        max_digits=7,
        widget=forms.NumberInput(attrs={
            "min": "50",
            "max": "50000",
            "step": "50",
            "inputmode": "decimal",
            "placeholder": "500",
        }),
    )


class DataPurchaseForm(PurchaseForm):
    plan_id = forms.ChoiceField(
        label="Data plan",
        choices=tuple(
            (plan["id"], f'{plan["network"]} · {plan["dataPlan"]} · {plan["validity"]} · ₦{plan["amount"]}')
            for plan in DATA_PLANS
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        selected_plan = next(
            (plan for plan in DATA_PLANS if plan["id"] == cleaned_data.get("plan_id")),
            None,
        )
        selected_network = dict(NETWORKS).get(cleaned_data.get("network"))
        if selected_plan and selected_network != selected_plan["network"]:
            self.add_error("plan_id", "Choose a plan for the selected network.")
        cleaned_data["selected_plan"] = selected_plan
        return cleaned_data
