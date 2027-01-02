from uuid import uuid4
import hashlib
import hmac
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render

from .models import SetupGuard, Transaction, PlatformConfiguration, BusinessProfile, Wallet, WalletLedger, BillStackVirtualAccount, CustomerContact
from .forms import (
    AirtimePurchaseForm,
    BusinessProfileForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    DataPurchaseForm,
)
from .crypto import encrypt_secret, encryption_is_configured, decrypt_secret
from .demo_provider import get_demo_catalog, process_demo_purchase
from .medersub import get_public_catalog, request_v1, MederSubAPIError
from .billstack import provision_virtual_account, BillStackError


class InitialAdminForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


def landing(request):
    if not get_user_model().objects.filter(is_superuser=True).exists():
        return redirect("initial_setup")
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "core/landing.html")


def initial_setup(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        messages.info(request, "Initial setup has already been completed. Please sign in.")
        return redirect("login")

    form = InitialAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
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
    if request.user.is_authenticated:
        return redirect("dashboard")
    if not get_user_model().objects.filter(is_superuser=True).exists():
        return redirect("initial_setup")
    form = CustomerRegistrationForm(request.POST or None)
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
    profile = BusinessProfile.objects.first()
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    billstack_accounts = BillStackVirtualAccount.objects.filter(user=request.user)
    billstack_enabled = PlatformConfiguration.objects.filter(is_active=True, billstack_enabled=True).exists()
    theme = profile.dashboard_theme if profile else BusinessProfile.DashboardTheme.MEDERSUB
    template = "core/dashboard_medersub.html" if theme == BusinessProfile.DashboardTheme.MEDERSUB else "core/dashboard.html"
    return render(request, template, {
        "total_transactions": qs.count(),
        "successful_transactions": qs.filter(status="success").count(),
        "pending_transactions": qs.filter(status="pending").count(),
        "recent_transactions": qs[:6],
        "demo_mode": settings.DEMO_PURCHASES_ENABLED,
        "wallet": wallet,
        "billstack_accounts": billstack_accounts,
        "billstack_enabled": billstack_enabled,
    })


@login_required
def profile(request):
    form = CustomerProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("profile")
    return render(request, "core/profile.html", {"form": form})


@login_required
def services(request):
    catalog = None
    error = None
    if settings.DEMO_PURCHASES_ENABLED:
        catalog = get_demo_catalog()
    else:
        try:
            payload = get_public_catalog()
            catalog = payload.get("data", {})
        except MederSubAPIError as exc:
            error = str(exc)
    counts = {key: len(catalog.get(key, [])) for key in ("airtime", "dataPlans", "cablePlans", "electricity", "education", "rechargePinPlans")} if catalog else {}
    return render(request, "core/services.html", {
        "catalog": catalog,
        "catalog_counts": counts,
        "catalog_error": error,
        "data_plans": (catalog or {}).get("dataPlans", [])[:18],
        "demo_mode": settings.DEMO_PURCHASES_ENABLED,
    })


@login_required
def purchase(request, service):
    forms = {
        "airtime": (AirtimePurchaseForm, "Airtime"),
        "data": (DataPurchaseForm, "Data"),
    }
    if service not in forms:
        return redirect("dashboard")

    form_class, service_label = forms[service]
    form = form_class(request.POST or None)
    if request.method == "POST":
        if not settings.DEMO_PURCHASES_ENABLED:
            messages.error(request, "Demo purchases are disabled. No order or charge was made.")
            return redirect("dashboard")
        if form.is_valid():
            details = form.cleaned_data
            amount = (
                details["amount"]
                if service == "airtime"
                else details["selected_plan"]["amount"]
            )
            network = dict(form.fields["network"].choices)[details["network"]]
            result = process_demo_purchase(service, network, amount)
            description = (
                f'{network} {details["selected_plan"]["dataPlan"]}'
                if service == "data"
                else f"{network} airtime"
            )
            with transaction.atomic():
                Transaction.objects.create(
                    user=request.user,
                    reference=f"DEMO-{uuid4().hex.upper()}",
                    service=service,
                    description=description,
                    amount=amount,
                    status=Transaction.Status.SUCCESS,
                    provider_reference=result["provider_reference"],
                    response_data=result["response_data"],
                )
            messages.success(request, "Demo purchase completed. No payment was taken and no service was delivered.")
            return redirect("transactions")

    return render(request, "core/purchase.html", {
        "form": form,
        "service": service,
        "service_label": service_label,
        "demo_mode": settings.DEMO_PURCHASES_ENABLED,
        "data_plans": [
            {**plan, "network_code": plan["id"].split("-", 1)[0]}
            for plan in get_demo_catalog()["dataPlans"]
        ] if service == "data" else [],
    })

@login_required
@user_passes_test(lambda user: user.is_staff)
def admin_services(request):
    """Staff-only, read-only view of actual VTU network catalogues."""
    catalog = None
    catalog_error = None
    try:
        catalog = get_public_catalog().get("data", {})
    except MederSubAPIError as exc:
        catalog_error = str(exc)

    networks = []
    airtime = (catalog or {}).get("airtime", [])
    data_plans = (catalog or {}).get("dataPlans", [])
    for code, label in (("AIRTEL", "Airtel"), ("GLO", "Glo"), ("MTN", "MTN"), ("T2MOBILE", "T2mobile")):
        aliases = {code}
        if code == "T2MOBILE":
            aliases.update({"T2", "9MOBILE"})
        airtime_count = sum(1 for item in airtime if str(item.get("network", "")).upper() in aliases)
        data_count = sum(1 for item in data_plans if str(item.get("network", "")).upper() in aliases)
        networks.append({
            "name": label, "airtime_count": airtime_count, "data_count": data_count,
            "airtime_available": airtime_count > 0, "data_available": data_count > 0,
        })

    definitions = (
        ("rechargePinPlans", "Recharge PINs", "Airtime PIN vouchers", "⌁"),
        ("cablePlans", "TV subscription", "Cable and television plans", "▣"),
        ("electricity", "Electricity", "Utility bill catalogue", "ϟ"),
        ("education", "Education", "Exam and education services", "▧"),
    )
    other_services = []
    for key, name, description, icon in definitions:
        entries = (catalog or {}).get(key, []) if catalog is not None else []
        other_services.append({
            "key": key, "name": name, "description": description,
            "icon": icon, "count": len(entries),
        })
    return render(request, "core/admin_services.html", {
        "networks": networks, "other_services": other_services,
        "catalog_connected": catalog is not None, "catalog_error": catalog_error,
    })

@login_required
def transactions(request):
    all_transactions = Transaction.objects.filter(user=request.user)
    status_filter = request.GET.get("status", "").strip()
    service_filter = request.GET.get("service", "").strip()
    search_query = request.GET.get("q", "").strip()

    filtered_transactions = all_transactions
    valid_statuses = {value for value, _label in Transaction.Status.choices}
    if status_filter in valid_statuses:
        filtered_transactions = filtered_transactions.filter(status=status_filter)
    else:
        status_filter = ""
    if service_filter:
        filtered_transactions = filtered_transactions.filter(service__iexact=service_filter)
    if search_query:
        filtered_transactions = filtered_transactions.filter(
            Q(reference__icontains=search_query)
            | Q(service__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    paginator = Paginator(filtered_transactions, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "core/transactions.html", {
        "transactions": page_obj.object_list,
        "page_obj": page_obj,
        "status_filter": status_filter,
        "service_filter": service_filter,
        "search_query": search_query,
        "service_options": all_transactions.order_by().values_list("service", flat=True).distinct(),
        "transaction_total": all_transactions.count(),
        "transaction_successful": all_transactions.filter(status=Transaction.Status.SUCCESS).count(),
        "transaction_pending": all_transactions.filter(status=Transaction.Status.PENDING).count(),
        "transaction_failed": all_transactions.filter(status=Transaction.Status.FAILED).count(),
        "filtered_count": paginator.count,
    })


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
        elif key and not encryption_is_configured():
            messages.error(request, "API key encryption is not configured yet. Set an owner encryption code in Django admin first.")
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
    api_connected = bool(api_config and api_config.encrypted_api_key and api_config.is_active)
    profile_complete = bool(
        profile
        and profile.business_name.strip()
        and profile.tagline.strip()
        and (profile.support_phone or profile.support_whatsapp or profile.support_email)
    )
    return render(request, "core/owner_setup.html", {
        "form": form,
        "api_connected": api_connected,
        "profile_complete": profile_complete,
    })



def _billstack_webhook_signature_valid(raw_body, timestamp, signature, secret):
    if not timestamp or not signature or not secret:
        return False
    try:
        timestamp_value = int(timestamp)
    except (TypeError, ValueError):
        return False
    timestamp_seconds = timestamp_value / 1000 if timestamp_value > 10**12 else timestamp_value
    import time
    if abs(time.time() - timestamp_seconds) > 300:
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        f"{timestamp}.{raw_body}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    supplied = signature.strip()
    if supplied.lower().startswith("sha256="):
        supplied = supplied[7:]
    return hmac.compare_digest(expected, supplied.lower())


@csrf_exempt
def billstack_webhook(request):
    if request.method != "POST":
        return JsonResponse({"status": "ok", "provider": "billstack", "endpoint": "webhook"})
    config = PlatformConfiguration.objects.filter(is_active=True, billstack_enabled=True).first()
    if not config:
        return JsonResponse({"error": "BillStack is not enabled."}, status=503)
    encrypted_secret = config.encrypted_billstack_webhook_secret or config.encrypted_billstack_api_key
    if not encrypted_secret:
        return JsonResponse({"error": "BillStack webhook credentials are not configured."}, status=503)
    try:
        secret = decrypt_secret(encrypted_secret)
    except (RuntimeError, ValueError):
        return JsonResponse({"error": "Webhook verification is not configured."}, status=503)

    try:
        raw_body = request.body.decode("utf-8")
    except UnicodeDecodeError:
        return JsonResponse({"error": "Invalid webhook encoding."}, status=400)
    timestamp = request.headers.get("x-wiaxy-timestamp", "")
    signature = request.headers.get("x-wiaxy-signature-256", "")
    if not _billstack_webhook_signature_valid(raw_body, timestamp, signature, secret):
        return JsonResponse({"error": "Invalid webhook signature."}, status=401)

    try:
        payload = json.loads(raw_body)
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "Invalid webhook payload."}, status=400)
    event = str(payload.get("event", "")).upper()
    data = payload.get("data") or {}
    if not isinstance(data, dict):
        return JsonResponse({"error": "Invalid payment details."}, status=400)
    if event not in {"PAYMENT_NOTIFICATION", "PAYMENT_NOTIFIFICATION"}:
        return JsonResponse({"received": True, "ignored": True}, status=200)
    if str(data.get("type", "")).upper() != "RESERVED_ACCOUNT_TRANSACTION":
        return JsonResponse({"received": True, "ignored": True}, status=200)

    payment_reference = str(data.get("reference") or "").strip()
    merchant_reference = str(data.get("merchant_reference") or "").strip()
    try:
        amount = Decimal(str(data.get("amount", "")))
    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse({"error": "Invalid payment amount."}, status=400)
    currency = str(data.get("currency") or payload.get("currency") or "NGN").upper()
    if not payment_reference or not merchant_reference or not amount.is_finite() or amount <= 0:
        return JsonResponse({"error": "Missing or invalid payment details."}, status=400)
    if amount > Decimal("999999999999.99"):
        return JsonResponse({"error": "Payment amount exceeds the supported limit."}, status=400)
    try:
        if amount != amount.quantize(Decimal("0.01")):
            return JsonResponse({"error": "Payment amount must have no more than two decimal places."}, status=400)
    except InvalidOperation:
        return JsonResponse({"error": "Invalid payment amount."}, status=400)
    if currency != "NGN":
        return JsonResponse({"error": "Unsupported payment currency."}, status=400)

    try:
        with transaction.atomic():
            account = BillStackVirtualAccount.objects.select_for_update().select_related("user").filter(
                merchant_reference=merchant_reference
            ).first()
            if not account or account.status != BillStackVirtualAccount.Status.ACTIVE:
                return JsonResponse({"error": "Virtual account not found or inactive."}, status=503)
            notified_number = str((data.get("account") or {}).get("account_number") or "").strip()
            if notified_number and notified_number != account.account_number:
                return JsonResponse({"error": "Virtual account number mismatch."}, status=400)

            wallet, _ = Wallet.objects.get_or_create(user=account.user)
            wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)
            ledger_reference = f"BILLSTACK-{payment_reference}"
            existing = WalletLedger.objects.filter(reference=ledger_reference).first()
            if existing:
                return JsonResponse({"received": True, "duplicate": True, "reference": payment_reference})
            wallet.balance = wallet.balance + amount
            wallet.save(update_fields=["balance", "updated_at"])
            WalletLedger.objects.create(
                wallet=wallet,
                reference=ledger_reference,
                entry_type=WalletLedger.EntryType.DEPOSIT,
                amount=amount,
                balance_after=wallet.balance,
                description=f"BillStack deposit · {account.bank_name}",
                metadata={
                    "provider": "billstack",
                    "payment_reference": payment_reference,
                    "merchant_reference": merchant_reference,
                    "wiaxy_ref": data.get("wiaxy_ref"),
                    "currency": currency,
                },
            )
    except Exception:
        return JsonResponse({"error": "Unable to process payment. Please retry."}, status=500)

    return JsonResponse({"received": True, "credited": str(amount), "reference": payment_reference}, status=200)



@login_required
def billstack_accounts(request):
    config = PlatformConfiguration.objects.filter(is_active=True, billstack_enabled=True).first()
    accounts = BillStackVirtualAccount.objects.filter(user=request.user)
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    error = None
    if request.method == "GET" and config and config.billstack_auto_funding and not accounts.exists():
        contact = CustomerContact.objects.filter(user=request.user).first()
        if contact and contact.phone_number and request.user.email:
            try:
                auto_bank = config.billstack_default_bank
                if auto_bank == "PALMPAY":
                    auto_bank = "PROVIDUS"
                provision_virtual_account(config, request.user, contact.phone_number, auto_bank)
                accounts = BillStackVirtualAccount.objects.filter(user=request.user)
            except BillStackError as exc:
                error = str(exc)
    if request.method == "POST":
        if not config:
            error = "BillStack virtual accounts are not enabled by the business owner."
        else:
            contact = CustomerContact.objects.filter(user=request.user).first()
            try:
                with transaction.atomic():
                    # Serialize account creation per customer so double taps cannot create duplicate remote accounts.
                    get_user_model().objects.select_for_update().get(pk=request.user.pk)
                    provision_virtual_account(
                        config,
                        request.user,
                        contact.phone_number if contact else "",
                        request.POST.get("bank") or config.billstack_default_bank,
                    )
                messages.success(request, "Your dedicated bank account is ready.")
                return redirect("billstack_accounts")
            except BillStackError as exc:
                error = str(exc)
    return render(request, "core/billstack_accounts.html", {
        "accounts": accounts,
        "wallet": wallet,
        "billstack_enabled": bool(config),
        "default_bank": config.billstack_default_bank if config else "",
        "enabled_banks": [(code, label) for code, label in PlatformConfiguration._meta.get_field("billstack_default_bank").choices if code != "PALMPAY"],
        "error": error,
    })
