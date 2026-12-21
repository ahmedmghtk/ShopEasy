from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from products.models import Product
from .services import add_to_cart, get_existing_cart, remove_from_cart, update_cart_item


def cart_detail_view(request):
    cart = get_existing_cart(request)
    items = cart.items.select_related("product", "product__brand").all() if cart else []
    subtotal = cart.subtotal if cart else Decimal("0.00")
    free_threshold = Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
    remaining_for_free = max(Decimal("0.00"), free_threshold - subtotal)
    shipping_estimate = (
        Decimal("0.00")
        if subtotal == 0 or subtotal >= free_threshold
        else Decimal(str(settings.STANDARD_SHIPPING_COST))
    )
    return render(
        request,
        "cart/cart_detail.html",
        {
            "cart": cart,
            "items": items,
            "subtotal": subtotal,
            "shipping_estimate": shipping_estimate,
            "estimated_total": subtotal + shipping_estimate,
            "free_shipping_threshold": free_threshold,
            "remaining_for_free": remaining_for_free,
        },
    )


@require_POST
def cart_add_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    raw_qty = request.POST.get("quantity", 1)
    try:
        quantity = int(raw_qty)
    except (TypeError, ValueError):
        ok, msg = False, "Quantité invalide."
    else:
        ok, msg = add_to_cart(request, product, quantity)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        cart = get_existing_cart(request)
        return JsonResponse(
            {
                "success": ok,
                "message": msg,
                "cart_count": cart.total_items if cart else 0,
                "cart_subtotal": f"{cart.subtotal:.2f}" if cart else "0.00",
            },
            status=200 if ok else 400,
        )

    messages.success(request, msg) if ok else messages.error(request, msg)
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("cart:detail")


@require_POST
def cart_update_view(request, item_id):
    try:
        quantity = int(request.POST.get("quantity", ""))
    except (TypeError, ValueError):
        messages.error(request, "Veuillez saisir une quantité numérique valide.")
        return redirect("cart:detail")
    ok, msg = update_cart_item(request, item_id, quantity)
    messages.success(request, msg) if ok else messages.error(request, msg)
    return redirect("cart:detail")


@require_POST
def cart_remove_view(request, item_id):
    ok, msg = remove_from_cart(request, item_id)
    messages.info(request, msg) if ok else messages.error(request, msg)
    return redirect("cart:detail")
