from cryptography.fernet import Fernet
from decimal import Decimal

TEST_FIELD_ENCRYPTION_KEY = Fernet.generate_key().decode()
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

from .crypto import encrypt_secret, decrypt_secret, encrypt_owner_secret


class SecretEncryptionTests(TestCase):
    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_api_key_round_trip(self):
        key = "ms_live_test_credential_never_store_plaintext"
        encrypted = encrypt_secret(key)
        self.assertNotEqual(encrypted, key)
        self.assertEqual(decrypt_secret(encrypted), key)

    def test_admin_form_saves_owner_code_and_api_key(self):
        from .admin import PlatformConfigurationForm
        from .models import PlatformConfiguration

        owner_code = "my-own-secret-code-2027"
        api_key = "ms_live_admin_form_key_test"
        form = PlatformConfigurationForm(data={
            "name": "MederSub v1",
            "api_base_url": "https://medersub.vercel.app/api/v1",
            "is_active": "on",
            "encryption_secret": owner_code,
            "api_key": api_key,
        })
        self.assertTrue(form.is_valid(), form.errors)
        config = form.save()
        self.assertTrue(config.encrypted_encryption_secret)
        self.assertNotIn(owner_code, config.encrypted_encryption_secret)
        self.assertEqual(decrypt_secret(config.encrypted_api_key), api_key)

    def test_owner_can_use_an_arbitrary_encryption_code_from_admin_configuration(self):
        from .models import PlatformConfiguration

        owner_code = "my-private-medersub-code-2027"
        config = PlatformConfiguration.objects.create(
            encrypted_encryption_secret=encrypt_owner_secret(owner_code),
            encryption_salt="00112233445566778899aabbccddeeff",
        )
        api_key = "ms_live_owner_defined_secret_test"
        encrypted = encrypt_secret(api_key)
        self.assertNotEqual(encrypted, api_key)
        self.assertEqual(decrypt_secret(encrypted), api_key)
        self.assertNotIn(owner_code, config.encrypted_encryption_secret)

    @override_settings(FIELD_ENCRYPTION_KEY="not-a-valid-fernet-key")
    def test_invalid_encryption_key_is_reported_as_configuration_error(self):
        from .crypto import is_valid_fernet_key, encrypt_secret

        self.assertFalse(is_valid_fernet_key("not-a-valid-fernet-key"))
        with self.assertRaisesRegex(RuntimeError, "FIELD_ENCRYPTION_KEY is invalid"):
            encrypt_secret("ms_live_test_key")


class AuthenticationFlowTests(TestCase):
    def test_fresh_install_home_redirects_to_first_admin_setup(self):
        response = self.client.get(reverse("landing"))
        self.assertRedirects(response, reverse("initial_setup"))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_services_and_transactions_require_login(self):
        for route_name in ("services", "transactions"):
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)

    def test_public_landing_loads_after_initial_admin_exists(self):
        get_user_model().objects.create_superuser(
            username="site-owner", email="owner@example.com", password="StrongPass!9274"
        )
        response = self.client.get(reverse("landing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Get started")
        self.assertContains(response, "Sign in")

    def test_register_page_loads_after_initial_admin_exists(self):
        get_user_model().objects.create_superuser(
            username="site-owner", email="owner@example.com", password="StrongPass!9274"
        )
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)

    def test_public_registration_is_blocked_before_first_admin_setup(self):
        response = self.client.get(reverse("register"))
        self.assertRedirects(response, reverse("initial_setup"))

    def test_public_registration_never_creates_staff_or_superuser(self):
        get_user_model().objects.create_superuser(
            username="site-owner", email="owner@example.com", password="StrongPass!9274"
        )
        response = self.client.post(reverse("register"), {
            "username": "ordinary-customer",
            "password1": "StrongPass!9274",
            "password2": "StrongPass!9274",
        })
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username="ordinary-customer")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_first_admin_setup_creates_superuser(self):
        response = self.client.post(reverse("initial_setup"), {
            "username": "platform-owner",
            "email": "owner@example.com",
            "password1": "StrongPass!9274",
            "password2": "StrongPass!9274",
        })
        self.assertEqual(response.status_code, 302)
        owner = get_user_model().objects.get(username="platform-owner")
        self.assertTrue(owner.is_staff)
        self.assertTrue(owner.is_superuser)
        self.assertEqual(response.url, reverse("owner_setup"))

    def test_setup_is_disabled_after_superuser_exists(self):
        User = get_user_model()
        User.objects.create_superuser(username="existing-owner", email="owner@example.com", password="StrongPass!9274")
        response = self.client.get(reverse("initial_setup"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("login"))
        self.assertEqual(User.objects.filter(is_superuser=True).count(), 1)

    def test_setup_guard_row_exists(self):
        from .models import SetupGuard
        self.assertTrue(SetupGuard.objects.filter(pk=1).exists())


class BusinessBrandingSetupTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(
            username="brand-owner", email="brand@example.com", password="StrongPass!9274"
        )
        self.client.force_login(self.owner)

    def test_owner_setup_requires_staff(self):
        customer = get_user_model().objects.create_user(username="brand-customer", password="StrongPass!9274")
        self.client.force_login(customer)
        response = self.client.get(reverse("owner_setup"))
        self.assertEqual(response.status_code, 302)

    def test_owner_can_save_business_identity_without_api_key(self):
        response = self.client.post(reverse("owner_setup"), {
            "business_name": "BrightTopup",
            "tagline": "Top up without stress",
            "logo_url": "",
            "support_phone": "+2348000000000",
            "support_whatsapp": "+2348000000000",
            "support_email": "help@example.com",
            "primary_color": "#123456",
            "secondary_color": "#654321",
            "api_key": "",
        })
        self.assertEqual(response.status_code, 302)
        from .models import BusinessProfile
        profile = BusinessProfile.objects.get(pk=1)
        self.assertEqual(profile.business_name, "BrightTopup")
        self.assertEqual(profile.primary_color, "#123456")

    def test_owner_setup_rejects_invalid_api_key_format(self):
        response = self.client.post(reverse("owner_setup"), {
            "business_name": "BrightTopup",
            "tagline": "Top up without stress",
            "logo_url": "",
            "support_phone": "",
            "support_whatsapp": "",
            "support_email": "",
            "primary_color": "#123456",
            "secondary_color": "#654321",
            "api_key": "not-a-real-key",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MederSub v1 API keys begin with ms_live_")

    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_owner_api_key_is_encrypted_before_storage(self):
        from .models import PlatformConfiguration
        api_key = "ms_live_owner_account_key_test"
        response = self.client.post(reverse("owner_setup"), {
            "business_name": "BrightTopup",
            "tagline": "Top up without stress",
            "logo_url": "",
            "support_phone": "",
            "support_whatsapp": "",
            "support_email": "",
            "primary_color": "#123456",
            "secondary_color": "#654321",
            "api_key": api_key,
        })
        self.assertEqual(response.status_code, 302)
        config = PlatformConfiguration.objects.get()
        self.assertNotEqual(config.encrypted_api_key, api_key)
        self.assertEqual(decrypt_secret(config.encrypted_api_key), api_key)

    @patch("core.views.request_v1", return_value={"status": "success"})
    def test_owner_connection_check_uses_read_only_balance_endpoint(self, mock_request):
        response = self.client.post(reverse("owner_setup"), {"action": "test_connection"})
        self.assertEqual(response.status_code, 302)
        mock_request.assert_called_once_with("GET", "balance")


class APISettingsConnectionTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(
            username="api-owner", email="api-owner@example.com", password="StrongPass!9274"
        )
        self.client.force_login(self.owner)

    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    @patch("core.views.request_v1", return_value={"status": "success", "data": {"balance": 1234}})
    def test_api_settings_connection_check_uses_read_only_balance_endpoint(self, mock_request):
        from .models import PlatformConfiguration

        PlatformConfiguration.objects.create(
            encrypted_api_key=encrypt_secret("ms_live_api_settings_test_key")
        )
        response = self.client.post(reverse("api_settings"), {"action": "test_connection"})

        self.assertRedirects(response, reverse("api_settings"))
        mock_request.assert_called_once_with("GET", "balance")
        self.assertTrue(any("Connection successful" in str(message) for message in response.wsgi_request._messages))

    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    @patch("core.views.request_v1")
    def test_api_settings_connection_check_displays_api_errors(self, mock_request):
        from .medersub import MederSubAPIError
        from .models import PlatformConfiguration

        PlatformConfiguration.objects.create(
            encrypted_api_key=encrypt_secret("ms_live_api_settings_test_key")
        )
        mock_request.side_effect = MederSubAPIError("Invalid API credentials.")
        response = self.client.post(reverse("api_settings"), {"action": "test_connection"})

        self.assertRedirects(response, reverse("api_settings"))
        self.assertTrue(any("Connection test failed" in str(message) for message in response.wsgi_request._messages))

    def test_api_settings_is_not_available_to_customers(self):
        customer = get_user_model().objects.create_user(
            username="api-customer", password="StrongPass!9274"
        )
        self.client.force_login(customer)
        response = self.client.get(reverse("api_settings"))
        self.assertRedirects(response, reverse("dashboard"))



class DashboardThemeAndCustomerProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="dashboard-customer",
            email="dashboard@example.com",
            password="StrongPass!9274",
        )
        self.client.force_login(self.user)

    def test_dashboard_uses_medersub_theme_by_default(self):
        from .models import BusinessProfile

        BusinessProfile.objects.create(business_name="BrightTopup")
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/dashboard_medersub.html")
        self.assertContains(response, "WALLET BALANCE")
        self.assertContains(response, "Fund Wallet")
        self.assertContains(response, "Recharge PIN")

    def test_dashboard_can_use_modern_theme(self):
        from .models import BusinessProfile

        BusinessProfile.objects.create(
            business_name="BrightTopup",
            dashboard_theme=BusinessProfile.DashboardTheme.MODERN,
        )
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/dashboard.html")

    def test_customer_can_update_profile_details(self):
        response = self.client.post(reverse("profile"), {
            "first_name": "Dashboard",
            "last_name": "Tester",
            "email": "updated@example.com",
        })

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Dashboard")
        self.assertEqual(self.user.last_name, "Tester")
        self.assertEqual(self.user.email, "updated@example.com")

    def test_customer_settings_page_loads_password_change_form(self):
        response = self.client.get(reverse("settings"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Change password")
        self.assertContains(response, "Old password")



class DashboardThemeOwnerSelectionTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(
            username="theme-owner",
            email="theme-owner@example.com",
            password="StrongPass!9274",
        )
        self.client.force_login(self.owner)

    def test_owner_setup_exposes_dashboard_theme_choices(self):
        response = self.client.get(reverse("owner_setup"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MederSub-inspired")
        self.assertContains(response, "Modern workspace")

    def test_owner_can_switch_dashboard_theme(self):
        from .models import BusinessProfile

        response = self.client.post(reverse("owner_setup"), {
            "business_name": "BrightTopup",
            "tagline": "Top up without stress",
            "logo_url": "",
            "support_phone": "",
            "support_whatsapp": "",
            "support_email": "",
            "primary_color": "#f20b70",
            "secondary_color": "#4169e1",
            "dashboard_theme": BusinessProfile.DashboardTheme.MODERN,
            "api_key": "",
        })

        self.assertEqual(response.status_code, 302)
        profile = BusinessProfile.objects.get(pk=1)
        self.assertEqual(profile.dashboard_theme, BusinessProfile.DashboardTheme.MODERN)


class TransactionHistoryExperienceTests(TestCase):
    def setUp(self):
        from .models import Transaction

        self.user = get_user_model().objects.create_user(
            username="history-customer",
            email="history@example.com",
            password="StrongPass!9274",
        )
        self.client.force_login(self.user)
        self.successful = Transaction.objects.create(
            user=self.user, reference="TX-SUCCESS-001", service="data",
            description="MTN 2GB plan", amount="500.00", status="success",
        )
        Transaction.objects.create(
            user=self.user, reference="TX-PENDING-001", service="airtime",
            description="Airtime top-up", amount="200.00", status="pending",
        )
        Transaction.objects.create(
            user=self.user, reference="TX-FAILED-001", service="data",
            description="Airtel 1GB plan", amount="300.00", status="failed",
        )

    def test_history_shows_user_only_summary_and_filters(self):
        response = self.client.get(reverse("transactions"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Transaction history")
        self.assertEqual(response.context["transaction_total"], 3)
        self.assertEqual(response.context["transaction_successful"], 1)
        self.assertEqual(response.context["transaction_pending"], 1)
        self.assertEqual(response.context["transaction_failed"], 1)

    def test_history_filters_by_status(self):
        response = self.client.get(reverse("transactions"), {"status": "success"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["filtered_count"], 1)
        self.assertEqual(response.context["transactions"][0].reference, "TX-SUCCESS-001")

    def test_history_searches_reference_service_and_description(self):
        response = self.client.get(reverse("transactions"), {"q": "MTN 2GB"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["filtered_count"], 1)
        self.assertEqual(response.context["transactions"][0].reference, "TX-SUCCESS-001")

    def test_history_filters_by_service(self):
        response = self.client.get(reverse("transactions"), {"service": "airtime"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["filtered_count"], 1)
        self.assertEqual(response.context["transactions"][0].reference, "TX-PENDING-001")


class CustomerRegistrationProfileTests(TestCase):
    def test_registration_saves_optional_customer_profile_details(self):
        get_user_model().objects.create_superuser(
            username="registration-owner",
            email="owner@example.com",
            password="StrongPass!9274",
        )
        response = self.client.post(reverse("register"), {
            "first_name": "Test",
            "last_name": "Customer",
            "email": "test.customer@example.com",
            "username": "profile-customer",
            "password1": "StrongPass!9274",
            "password2": "StrongPass!9274",
        })

        self.assertRedirects(response, reverse("dashboard"))
        customer = get_user_model().objects.get(username="profile-customer")
        self.assertFalse(customer.is_staff)
        self.assertFalse(customer.is_superuser)
        self.assertEqual(customer.first_name, "Test")
        self.assertEqual(customer.last_name, "Customer")
        self.assertEqual(customer.email, "test.customer@example.com")

    def test_registration_still_allows_existing_minimal_form_submissions(self):
        get_user_model().objects.create_superuser(
            username="minimal-registration-owner",
            email="owner@example.com",
            password="StrongPass!9274",
        )
        response = self.client.post(reverse("register"), {
            "username": "minimal-customer",
            "password1": "StrongPass!9274",
            "password2": "StrongPass!9274",
        })

        self.assertRedirects(response, reverse("dashboard"))
        customer = get_user_model().objects.get(username="minimal-customer")
        self.assertEqual(customer.email, "")


class LocalDemoPurchaseTests(TestCase):
    def setUp(self):
        from .models import BusinessProfile

        self.user = get_user_model().objects.create_user(
            username="demo-customer",
            password="StrongPass!9274",
        )
        BusinessProfile.objects.create(business_name="Demo VTU")
        self.client.force_login(self.user)

    @override_settings(DEBUG=True, DEMO_PURCHASES_ENABLED=True)
    @patch("core.views.process_demo_purchase", return_value={
        "status": "success",
        "provider_reference": "MOCK-TEST-001",
        "response_data": {"provider": "local-demo", "simulated": True},
    })
    def test_airtime_demo_purchase_creates_successful_history_without_sending_number(self, mock_purchase):
        from .models import Transaction

        response = self.client.post(reverse("purchase_airtime"), {
            "network": "MTN",
            "phone_number": "+234 801 234 5678",
            "amount": "500",
        })

        self.assertRedirects(response, reverse("transactions"))
        transaction_record = Transaction.objects.get(user=self.user)
        self.assertEqual(transaction_record.status, Transaction.Status.SUCCESS)
        self.assertEqual(transaction_record.description, "MTN airtime")
        self.assertEqual(transaction_record.amount, 500)
        self.assertNotIn("8012345678", str(transaction_record.response_data))
        mock_purchase.assert_called_once_with("airtime", "MTN", transaction_record.amount)

    @override_settings(DEBUG=True, DEMO_PURCHASES_ENABLED=True)
    @patch("core.views.process_demo_purchase", return_value={
        "status": "success",
        "provider_reference": "MOCK-TEST-002",
        "response_data": {"provider": "local-demo", "simulated": True},
    })
    def test_data_demo_purchase_records_catalogue_price(self, mock_purchase):
        from .models import Transaction

        response = self.client.post(reverse("purchase_data"), {
            "network": "AIRTEL",
            "phone_number": "08012345678",
            "plan_id": "AIRTEL-1GB-30D",
        })

        self.assertRedirects(response, reverse("transactions"))
        transaction_record = Transaction.objects.get(user=self.user)
        self.assertEqual(transaction_record.status, Transaction.Status.SUCCESS)
        self.assertEqual(transaction_record.description, "Airtel 1 GB")
        self.assertEqual(transaction_record.amount, 400)
        mock_purchase.assert_called_once_with("data", "Airtel", "400.00")
        self.assertContains(self.client.get(reverse("transactions")), "Demo only")
        self.assertContains(self.client.get(reverse("dashboard")), "Demo only")

    @override_settings(DEBUG=True, DEMO_PURCHASES_ENABLED=True)
    @patch("core.views.process_demo_purchase")
    def test_demo_data_form_rejects_a_plan_for_a_different_network(self, mock_purchase):
        from .models import Transaction

        response = self.client.post(reverse("purchase_data"), {
            "network": "GLO",
            "phone_number": "08012345678",
            "plan_id": "MTN-1GB-30D",
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a plan for the selected network.")
        self.assertFalse(Transaction.objects.filter(user=self.user).exists())
        mock_purchase.assert_not_called()

    @override_settings(DEBUG=False, DEMO_PURCHASES_ENABLED=False)
    @patch("core.views.process_demo_purchase")
    def test_purchase_post_is_rejected_when_demo_mode_is_disabled(self, mock_purchase):
        from .models import Transaction

        response = self.client.post(reverse("purchase_airtime"), {
            "network": "MTN",
            "phone_number": "08012345678",
            "amount": "500",
        })

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(Transaction.objects.filter(user=self.user).exists())
        mock_purchase.assert_not_called()

    @override_settings(DEBUG=True, DEMO_PURCHASES_ENABLED=True)
    def test_dashboard_shortcuts_open_the_demo_purchase_flows(self):
        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, reverse("purchase_airtime"))
        self.assertContains(response, reverse("purchase_data"))


class AdminServicesPageTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(
            username="services-owner", email="services-owner@example.com", password="StrongPass!9274"
        )
        self.customer = get_user_model().objects.create_user(
            username="services-customer", password="StrongPass!9274"
        )

    def test_admin_services_requires_staff(self):
        self.client.force_login(self.customer)
        response = self.client.get("/admin/services/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    @patch("core.views.get_public_catalog", return_value={"data": {
        "airtime": [{"network": "MTN"}],
        "dataPlans": [{"network": "MTN"}],
        "cablePlans": [],
        "electricity": [{"provider": "IKEDC"}],
        "education": [],
        "rechargePinPlans": [{"network": "Airtel"}],
    }})
    def test_owner_sees_supported_service_catalogue_counts(self, mock_catalog):
        self.client.force_login(self.owner)
        response = self.client.get("/admin/services/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Service management")
        self.assertContains(response, "Airtime")
        self.assertContains(response, "MTN Airtime")
        self.assertContains(response, "MTN Data")
        self.assertContains(response, "Service entries")
        self.assertContains(response, "Data")
        self.assertContains(response, "TV subscription")
        self.assertContains(response, "Recharge PINs")
        self.assertNotContains(response, "Telegram")
        self.assertNotContains(response, "AHM7")
        self.assertNotContains(response, "Enable service")

    def test_admin_services_handles_catalogue_unavailable(self):
        from core.medersub import MederSubAPIError
        with patch("core.views.get_public_catalog", side_effect=MederSubAPIError("API not connected")):
            self.client.force_login(self.owner)
            response = self.client.get("/admin/services/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Catalogue unavailable")
        self.assertContains(response, "API not connected")



@override_settings(FIELD_ENCRYPTION_KEY=TEST_FIELD_ENCRYPTION_KEY)
class BillStackWebhookTests(TestCase):
    def setUp(self):
        from .crypto import encrypt_secret
        from .models import PlatformConfiguration, BillStackVirtualAccount
        self.webhook_secret = "billstack-test-webhook-secret"
        PlatformConfiguration.objects.create(
            encrypted_billstack_webhook_secret=encrypt_secret(self.webhook_secret),
            billstack_enabled=True,
        )
        self.user = get_user_model().objects.create_user(
            username="funding-customer", email="funding@example.com", password="StrongPass!9274"
        )
        self.account = BillStackVirtualAccount.objects.create(
            user=self.user,
            merchant_reference="vtu-test-user-providus",
            account_number="0123456789",
            account_name="Funding Customer",
            bank_name="Providus Bank",
            bank_code="PROVIDUS",
        )

    def _post_payment(self, signature_override=None):
        import hashlib
        import hmac
        import json
        import time
        from django.test import Client
        timestamp = str(int(time.time()))
        payload = {
            "event": "PAYMENT_NOTIFICATION",
            "data": {
                "type": "RESERVED_ACCOUNT_TRANSACTION",
                "reference": "billstack-payment-001",
                "merchant_reference": self.account.merchant_reference,
                "amount": "1500.00",
                "currency": "NGN",
                "account": {"account_number": self.account.account_number},
            },
        }
        raw = json.dumps(payload, separators=(",", ":"))
        signature = hmac.new(
            self.webhook_secret.encode(),
            f"{timestamp}.{raw}".encode(),
            hashlib.sha256,
        ).hexdigest()
        client = Client()
        return client.post(
            "/webhooks/billstack/",
            data=raw,
            content_type="application/json",
            HTTP_X_WIAXY_TIMESTAMP=timestamp,
            HTTP_X_WIAXY_SIGNATURE_256=signature_override or signature,
        )

    def test_verified_payment_credits_wallet_once(self):
        from .models import Wallet, WalletLedger
        response = self._post_payment()
        self.assertEqual(response.status_code, 200, response.content)
        wallet = Wallet.objects.get(user=self.user)
        self.assertEqual(wallet.balance, Decimal("1500.00"))
        self.assertEqual(WalletLedger.objects.filter(wallet=wallet).count(), 1)

    def test_duplicate_notification_does_not_credit_twice(self):
        from .models import Wallet, WalletLedger
        first = self._post_payment()
        second = self._post_payment()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(Wallet.objects.get(user=self.user).balance, Decimal("1500.00"))
        self.assertEqual(WalletLedger.objects.count(), 1)

    def test_invalid_signature_is_rejected(self):
        response = self._post_payment(signature_override="0" * 64)
        self.assertEqual(response.status_code, 401)



class CustomerContactProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="contact-customer", email="contact@example.com", password="StrongPass!9274"
        )
        self.client.force_login(self.user)

    def test_customer_can_save_phone_number_for_billstack_account_setup(self):
        response = self.client.post(reverse("profile"), {
            "first_name": "Contact",
            "last_name": "Customer",
            "email": "contact@example.com",
            "phone_number": "08012345678",
        })
        self.assertEqual(response.status_code, 302)
        from .models import CustomerContact
        self.assertEqual(
            CustomerContact.objects.get(user=self.user).phone_number,
            "08012345678",
        )

    def test_invalid_customer_phone_number_is_rejected(self):
        response = self.client.post(reverse("profile"), {
            "first_name": "Contact",
            "last_name": "Customer",
            "email": "contact@example.com",
            "phone_number": "12345",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter an 11-digit Nigerian number")
