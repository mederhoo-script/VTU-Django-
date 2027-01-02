from django.contrib import admin
from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path("webhooks/billstack/", views.billstack_webhook, name="billstack_webhook"),
    path("wallet/bank-account/", views.billstack_accounts, name="billstack_accounts"),
    path("setup/", views.initial_setup, name="initial_setup"),
    path("owner/setup/", views.owner_setup, name="owner_setup"),
    path("admin/services/", views.admin_services, name="admin_services"),
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("settings/", auth_views.PasswordChangeView.as_view(
        template_name="core/settings.html",
        success_url=reverse_lazy("dashboard"),
    ), name="settings"),
    path("", views.landing, name="landing"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("services/", views.services, name="services"),
    path("services/airtime/", views.purchase, {"service": "airtime"}, name="purchase_airtime"),
    path("services/data/", views.purchase, {"service": "data"}, name="purchase_data"),
    path("transactions/", views.transactions, name="transactions"),
    path("settings/api/", views.api_settings, name="api_settings"),
]
