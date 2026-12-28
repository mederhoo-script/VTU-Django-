import re

from django.conf import settings

from .models import BusinessProfile


def business_branding(request):
    profile = BusinessProfile.objects.first()
    primary = profile.primary_color if profile and re.fullmatch(r"#[0-9a-fA-F]{6}", profile.primary_color or "") else "#f20b70"
    secondary = profile.secondary_color if profile and re.fullmatch(r"#[0-9a-fA-F]{6}", profile.secondary_color or "") else "#4169e1"
    return {
        "business_profile": profile,
        "brand_primary": primary,
        "brand_secondary": secondary,
        "provisioning_enabled": settings.PROVISIONING_ENABLED,
    }
