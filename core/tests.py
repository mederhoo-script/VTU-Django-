from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

from .crypto import encrypt_secret, decrypt_secret


class SecretEncryptionTests(TestCase):
    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_api_key_round_trip(self):
        key = "ms_live_test_credential_never_store_plaintext"
        encrypted = encrypt_secret(key)
        self.assertNotEqual(encrypted, key)
        self.assertEqual(decrypt_secret(encrypted), key)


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
        self.assertContains(response, "Wallet setup pending")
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
