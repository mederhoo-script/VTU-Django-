from django.conf import settings
from django.db import models


class SetupGuard(models.Model):
    """A persistent row used to serialize first-administrator setup."""
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)

    class Meta:
        verbose_name = "Initial setup lock"
        verbose_name_plural = "Initial setup lock"

    def __str__(self):
        return "Initial administrator setup guard"


class PlatformConfiguration(models.Model):
    name = models.CharField(max_length=80, default="MederSub v1")
    encrypted_api_key = models.TextField(blank=True)
    encrypted_encryption_secret = models.TextField(blank=True, help_text="Owner-provided encryption phrase, encrypted using the Django server secret.")
    encryption_salt = models.CharField(max_length=64, blank=True)
    api_base_url = models.URLField(default="https://medersub.vercel.app/api/v1")
    encrypted_billstack_api_key = models.TextField(blank=True)
    encrypted_billstack_webhook_secret = models.TextField(blank=True)
    billstack_enabled = models.BooleanField(default=False)
    billstack_auto_funding = models.BooleanField(default=True, help_text="Automatically provision the default bank account when a customer opens the funding page and has complete contact details.")
    billstack_default_bank = models.CharField(
        max_length=20,
        default="PROVIDUS",
        choices=[
            ("PROVIDUS", "Providus"),
            ("9PSB", "9PSB"),
            ("SAFEHAVEN", "SafeHaven"),
            ("BANKLY", "Bankly"),
            ("PALMPAY", "PalmPay"),
        ],
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "MederSub v1 connection"
        verbose_name_plural = "MederSub v1 connection"

    def __str__(self):
        return self.name


class BusinessProfile(models.Model):
    class DashboardTheme(models.TextChoices):
        MEDERSUB = "medersub", "MederSub-inspired"
        MODERN = "modern", "Modern workspace"

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    business_name = models.CharField(max_length=80, default="My VTU Business")
    tagline = models.CharField(max_length=160, default="Fast, reliable airtime and data")
    logo_url = models.URLField(blank=True)
    support_phone = models.CharField(max_length=24, blank=True)
    support_whatsapp = models.CharField(max_length=24, blank=True)
    support_email = models.EmailField(blank=True)
    primary_color = models.CharField(max_length=7, default="#f20b70")
    secondary_color = models.CharField(max_length=7, default="#4169e1")
    dashboard_theme = models.CharField(max_length=20, choices=DashboardTheme.choices, default=DashboardTheme.MEDERSUB)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Business branding"
        verbose_name_plural = "Business branding"

    def __str__(self):
        return self.business_name


class Transaction(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCESS = "success", "Successful"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vtu_transactions")
    reference = models.CharField(max_length=120, unique=True)
    service = models.CharField(max_length=40)
    description = models.CharField(max_length=180, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    provider_reference = models.CharField(max_length=120, blank=True)
    response_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} · {self.status}"


class Wallet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vtu_wallet")
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} · ₦{self.balance}"


class WalletLedger(models.Model):
    class EntryType(models.TextChoices):
        DEPOSIT = "deposit", "Deposit"
        PURCHASE = "purchase", "Purchase"
        REFUND = "refund", "Refund"
        ADJUSTMENT = "adjustment", "Adjustment"

    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="entries")
    reference = models.CharField(max_length=140, unique=True)
    entry_type = models.CharField(max_length=16, choices=EntryType.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2)
    description = models.CharField(max_length=180, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} · {self.amount}"


class BillStackVirtualAccount(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PENDING = "pending", "Pending"
        INACTIVE = "inactive", "Inactive"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="billstack_accounts")
    merchant_reference = models.CharField(max_length=120, unique=True)
    account_number = models.CharField(max_length=20, unique=True)
    account_name = models.CharField(max_length=160)
    bank_name = models.CharField(max_length=100)
    bank_code = models.CharField(max_length=20)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    raw_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.bank_name} · {self.account_number}"


class CustomerContact(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vtu_contact")
    phone_number = models.CharField(max_length=20, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} contact"
