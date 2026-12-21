import uuid
from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from cart.services import get_existing_cart
from .forms import CheckoutForm
from .models import Order
from .services import OrderCreationError, cancel_order, create_order_from_cart


@login_required
def checkout_view(request):
    cart = get_existing_cart(request)
    if not cart or not cart.items.exists():
        messages.warning(request, "Votre panier est vide.")
        return redirect("products:catalog")

    items = cart.items.select_related("product").all()
    subtotal = cart.subtotal
    free_threshold = Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
    standard_cost = Decimal("0.00") if subtotal >= free_threshold else Decimal(str(settings.STANDARD_SHIPPING_COST))
    express_cost = Decimal(str(settings.EXPRESS_SHIPPING_COST))

    if request.method == "POST":
        form = CheckoutForm(request.user, request.POST)
        if form.is_valid():
            try:
                order = create_order_from_cart(request.user, cart, form.cleaned_data)
            except OrderCreationError as exc:
                messages.error(request, str(exc))
                return redirect("cart:detail")

            request.session.pop("checkout_idempotency_key", None)
            if order.payment_method == Order.PAYMENT_STRIPE:
                return redirect("payments:create_stripe_checkout", order_number=order.order_number)

            messages.success(request, f"Votre commande {order.order_number} a bien été enregistrée !")
            return redirect("orders:confirmation", order_number=order.order_number)
    else:
        idem_key = request.session.get("checkout_idempotency_key") or uuid.uuid4().hex
        request.session["checkout_idempotency_key"] = idem_key
        form = CheckoutForm(request.user, initial={"idempotency_key": idem_key})

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "items": items,
            "subtotal": subtotal,
            "standard_cost": standard_cost,
            "express_cost": express_cost,
            "initial_total": subtotal + standard_cost,
            "free_shipping_threshold": free_threshold,
            "addresses": request.user.addresses.all(),
        },
    )


@login_required
def order_confirmation_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "orders/confirmation.html", {"order": order})


@login_required
def order_list_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product", "payments"),
        order_number=order_number,
        user=request.user,
    )
    timeline_steps = [
        (Order.STATUS_PENDING, "En attente", "fa-clock"),
        (Order.STATUS_CONFIRMED, "Confirmée", "fa-check-circle"),
        (Order.STATUS_PREPARING, "En préparation", "fa-box-open"),
        (Order.STATUS_SHIPPED, "Expédiée", "fa-truck-fast"),
        (Order.STATUS_DELIVERED, "Livrée", "fa-house-circle-check"),
    ]
    return render(request, "orders/order_detail.html", {"order": order, "timeline_steps": timeline_steps})


@login_required
@require_POST
def order_cancel_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    ok, msg = cancel_order(order, force_admin=False)
    messages.success(request, msg) if ok else messages.error(request, msg)
    return redirect("orders:detail", order_number=order.order_number)
