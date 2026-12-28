from django.conf import settings


def site_settings(request):
    """Expose global site configuration variables to all templates."""
    return {
        "CURRENCY_SYMBOL": getattr(settings, "CURRENCY_SYMBOL", "$"),
        "TAX_PERCENT": int(getattr(settings, "TAX_RATE", 0.05) * 100),
        "LATE_FEE_MULTIPLIER": getattr(settings, "LATE_FEE_MULTIPLIER", 1.5),
    }
