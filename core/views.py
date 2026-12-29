from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import redirect, render
from django.http import Http404
from django.core.management import call_command, CommandError
from io import StringIO
from .models import SetupGuard, Transaction, PlatformConfiguration, BusinessProfile
from .forms import BusinessProfileForm
from .crypto import encrypt_secret
from .medersub import get_public_catalog, request_v1, MederSubAPIError


class InitialAdminForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


def initial_setup(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        messages.info(request, "Initial setup has already been completed. Please sign in.")
        return redirect("login")

    form = InitialAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # SetupGuard row is created by migration 0002. Locking this persistent
        # row serializes simultaneous setup requests on PostgreSQL.
        with transaction.atomic():
            SetupGuard.objects.select_for_update().get(pk=1)
            if User.objects.filter(is_superuser=True).exists():
                messages.error(request, "An administrator has already been created. Sign in instead.")
                return redirect("login")
            admin_user = form.save(commit=False)
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
            form.save_m2m()
        login(request, admin_user)
        messages.success(request, "Your administrator account is ready. Welcome!")
        return redirect("owner_setup")

    return render(request, "registration/setup.html", {"form": form})


def register(request):
    if settings.PROVISIONING_ENABLED:
        raise Http404
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
def dashboard(request):
    if request.user.is_staff and not BusinessProfile.objects.exists():
        return redirect("owner_setup")
    qs = Transaction.objects.filter(user=request.user)
    return render(request, "core/dashboard.html", {"total_transactions": qs.count(), "successful_transactions": qs.filter(status="success").count(), "pending_transactions": qs.filter(status="pending").count(), "recent_transactions": qs[:6]})


@login_required
def services(request):
    catalog = None
    error = None
    try:
        payload = get_public_catalog()
        catalog = payload.get("data", {})
    except MederSubAPIError as exc:
        error = str(exc)
    counts = {key: len(catalog.get(key, [])) for key in ("airtime", "dataPlans", "cablePlans", "electricity", "education", "rechargePinPlans")} if catalog else {}
    return render(request, "core/services.html", {"catalog": catalog, "catalog_counts": counts, "catalog_error": error, "data_plans": (catalog or {}).get("dataPlans", [])[:18]})


@login_required
def transactions(request):
    return render(request, "core/transactions.html", {"transactions": Transaction.objects.filter(user=request.user)})


@login_required
def api_settings(request):
    if not request.user.is_staff:
        messages.error(request, "You do not have permission to manage API settings.")
        return redirect("dashboard")

    config = PlatformConfiguration.objects.first()
    if request.method == "POST" and request.POST.get("action") == "test_connection":
        try:
            result = request_v1("GET", "balance")
            if result.get("status") == "success":
                messages.success(request, "Connection successful. MederSub v1 responded to the read-only balance check.")
            else:
                messages.error(request, result.get("message", "MederSub responded, but the balance check was not successful."))
        except MederSubAPIError as exc:
            messages.error(request, f"Connection test failed: {exc}")
        return redirect("api_settings")

    if request.method == "POST":
        key = request.POST.get("api_key", "").strip()
        base_url = request.POST.get("api_base_url", "https://medersub.vercel.app/api/v1").strip()
        if key and not key.startswith("ms_live_"):
            messages.error(request, "That key format is not recognized. MederSub v1 keys begin with ms_live_.")
        elif key and not settings.FIELD_ENCRYPTION_KEY:
            messages.error(request, "API key encryption is not configured yet. Set FIELD_ENCRYPTION_KEY in the server environment first.")
        elif not key and not (config and config.encrypted_api_key):
            messages.error(request, "Enter the v1 API key to connect the platform.")
        else:
            if not config:
                config = PlatformConfiguration()
            config.api_base_url = base_url
            if key:
                config.encrypted_api_key = encrypt_secret(key)
            config.save()
            messages.success(request, "MederSub v1 connection saved.")
            return redirect("api_settings")
    return render(request, "core/api_settings.html", {"config": config})


@login_required
@user_passes_test(lambda user: user.is_superuser)
def installation_provisioning(request):
    if not settings.PROVISIONING_ENABLED:
        raise Http404

    credentials = None
    error = None
    if request.method == "POST":
        slug = request.POST.get("slug", "").strip()
        stream = StringIO()
        try:
            call_command("provision_installation", slug=slug, stdout=stream)
            credentials = stream.getvalue()
        except CommandError as exc:
            error = str(exc)

    response = render(request, "core/installation_provisioning.html", {
        "credentials": credentials,
        "provisioning_error": error,
    })
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    return response



@login_required
@user_passes_test(lambda user: user.is_staff)
def owner_setup(request):
    profile = BusinessProfile.objects.first()
    if request.method == "POST" and request.POST.get("action") == "test_connection":
        try:
            result = request_v1("GET", "balance")
            if result.get("status") == "success":
                messages.success(request, "MederSub v1 connection is working. The balance endpoint responded successfully.")
            else:
                messages.error(request, result.get("message", "The API responded, but did not confirm a successful balance request."))
        except MederSubAPIError as exc:
            messages.error(request, f"Connection test failed: {exc}")
        return redirect("owner_setup")

    form = BusinessProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        form.save_api_key()
        messages.success(request, "Your business profile has been saved.")
        return redirect("owner_setup")

    api_config = PlatformConfiguration.objects.first()
    return render(request, "core/owner_setup.html", {
        "form": form,
        "api_connected": bool(api_config and api_config.encrypted_api_key and api_config.is_active),
    })
