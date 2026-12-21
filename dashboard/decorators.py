from functools import wraps
from urllib.parse import urlencode
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse


def admin_required(view_func):
    """Restreint l'accès aux administrateurs (is_staff=True)."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Veuillez vous connecter avec un compte administrateur.")
            login_url = reverse("accounts:login")
            return redirect(f"{login_url}?{urlencode({'next': request.get_full_path()})}")
        if not request.user.is_staff:
            messages.error(request, "Accès refusé : cet espace est réservé aux administrateurs.")
            return redirect("core:home")
        return view_func(request, *args, **kwargs)
    return _wrapped
