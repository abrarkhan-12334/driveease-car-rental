from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def admin_required(view_func):
    """Restrict view access to authenticated Admin users."""

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_admin_user:
            messages.error(request, "You do not have permission to access the admin area.")
            return redirect("dashboard:customer")
        return view_func(request, *args, **kwargs)

    return _wrapped
