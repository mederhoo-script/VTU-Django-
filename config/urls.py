from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path("setup/", views.initial_setup, name="initial_setup"),
    path("operator/installations/", views.installation_provisioning, name="installation_provisioning"),
    path("owner/setup/", views.owner_setup, name="owner_setup"),
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("services/", views.services, name="services"),
    path("transactions/", views.transactions, name="transactions"),
    path("settings/api/", views.api_settings, name="api_settings"),
]
