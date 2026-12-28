from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect,render
from .models import Transaction,PlatformConfiguration
from .crypto import encrypt_secret
from .medersub import get_public_catalog,MederSubAPIError
def register(request):
    if request.user.is_authenticated: return redirect("dashboard")
    form=UserCreationForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.save()
        login(request,user)
        return redirect("dashboard")
    return render(request,"registration/register.html",{"form":form})
@login_required
def dashboard(request):
    qs=Transaction.objects.filter(user=request.user)
    return render(request,"core/dashboard.html",{"total_transactions":qs.count(),"successful_transactions":qs.filter(status="success").count(),"pending_transactions":qs.filter(status="pending").count(),"recent_transactions":qs[:6]})
@login_required
def services(request):
    catalog=None
    error=None
    try:
        payload=get_public_catalog()
        catalog=payload.get("data",{})
    except MederSubAPIError as exc: error=str(exc)
    counts={key:len(catalog.get(key,[])) for key in ("airtime","dataPlans","cablePlans","electricity","education","rechargePinPlans")} if catalog else {}
    return render(request,"core/services.html",{"catalog":catalog,"catalog_counts":counts,"catalog_error":error,"data_plans":(catalog or {}).get("dataPlans",[])[:18]})
@login_required
def transactions(request):
    return render(request,"core/transactions.html",{"transactions":Transaction.objects.filter(user=request.user)})
@login_required
def api_settings(request):
    if not request.user.is_staff:
        messages.error(request,"You do not have permission to manage API settings.")
        return redirect("dashboard")
    config=PlatformConfiguration.objects.first()
    if request.method=="POST":
        key=request.POST.get("api_key","").strip()
        base_url=request.POST.get("api_base_url","https://medersub.vercel.app/api/v1").strip()
        if key and not key.startswith("ms_live_"):
            messages.error(request,"That key format is not recognized. MederSub v1 keys begin with ms_live_.")
        elif key and not settings.FIELD_ENCRYPTION_KEY:
            messages.error(request,"API key encryption is not configured yet. Set FIELD_ENCRYPTION_KEY in the server environment first.")
        elif not key and not (config and config.encrypted_api_key):
            messages.error(request,"Enter the v1 API key to connect the platform.")
        else:
            if not config: config=PlatformConfiguration()
            config.api_base_url=base_url
            if key: config.encrypted_api_key=encrypt_secret(key)
            config.save()
            messages.success(request,"MederSub v1 connection saved.")
            return redirect("api_settings")
    return render(request,"core/api_settings.html",{"config":config})
