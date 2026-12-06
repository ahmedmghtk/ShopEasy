from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from .services import merge_guest_cart_into_user_cart


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    if not request:
        return
    old_session_key = getattr(request, "_pre_login_session_key", None) or request.session.session_key
    if old_session_key:
        merge_guest_cart_into_user_cart(old_session_key, user)
