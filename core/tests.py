from cryptography.fernet import Fernet
from django.test import TestCase, override_settings
from django.urls import reverse
from .crypto import encrypt_secret, decrypt_secret

class SecretEncryptionTests(TestCase):
    @override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_api_key_round_trip(self):
        key="ms_live_test_credential_never_store_plaintext"
        encrypted=encrypt_secret(key)
        self.assertNotEqual(encrypted,key)
        self.assertEqual(decrypt_secret(encrypted),key)

class AuthenticationFlowTests(TestCase):
    def test_dashboard_requires_login(self):
        response=self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code,302)
        self.assertIn(reverse("login"),response.url)

    def test_register_page_loads(self):
        response=self.client.get(reverse("register"))
        self.assertEqual(response.status_code,200)
