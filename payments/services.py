from django.conf import settings
from django.db import transaction
from django.utils import timezone
from orders.models import Order
from .models import Payment


def is_stripe_configured() -> bool:
    key = (settings.STRIPE_SECRET_KEY or "").strip()
    return bool(
        key
        and (key.startswith("sk_test_") or key.startswith("sk_live_"))
        and "votre_cle" not in key
    )


def create_stripe_checkout_session(order: Order, success_url: str, cancel_url: str):
    """Crée une session Stripe Checkout en mode test sans jamais stocker de données bancaires."""
    import stripe

    stripe.api_key = settings.STRIPE_SECRET_KEY
    line_items = []
    for item in order.items.all():
        line_items.append(
            {
                "price_data": {
                    "currency": settings.CURRENCY_CODE,
                    "product_data": {"name": item.product_name},
                    "unit_amount": int(round(item.unit_price * 100)),
                },
                "quantity": item.quantity,
            }
        )
    if order.shipping_cost > 0:
        line_items.append(
            {
                "price_data": {
                    "currency": settings.CURRENCY_CODE,
                    "product_data": {"name": order.get_shipping_method_display()},
                    "unit_amount": int(round(order.shipping_cost * 100)),
                },
                "quantity": 1,
            }
        )

    session = stripe.checkout.Session.create(
        mode="payment",
        payment_method_types=["card"],
        customer_email=order.user.email,
        line_items=line_items,
        metadata={"order_number": order.order_number},
        success_url=success_url,
        cancel_url=cancel_url,
    )

    Payment.objects.create(
        order=order,
        provider="stripe",
        stripe_session_id=session.id,
        amount=order.total_amount,
        currency=settings.CURRENCY_CODE,
        status=Payment.STATUS_PENDING,
    )
    return session


@transaction.atomic
def mark_order_paid(order: Order, session_id: str = "", payment_intent: str = "") -> None:
    order = Order.objects.select_for_update().get(pk=order.pk)
    if not order.is_paid:
        order.is_paid = True
        order.paid_at = timezone.now()
        if order.status == Order.STATUS_PENDING:
            order.status = Order.STATUS_CONFIRMED
        order.save(update_fields=["is_paid", "paid_at", "status", "updated_at"])

    payment = order.payments.filter(stripe_session_id=session_id).first() if session_id else order.payments.first()
    if payment:
        payment.status = Payment.STATUS_SUCCEEDED
        if payment_intent:
            payment.stripe_payment_intent = payment_intent
        payment.save(update_fields=["status", "stripe_payment_intent", "updated_at"])
    else:
        Payment.objects.create(
            order=order,
            provider="stripe",
            stripe_session_id=session_id,
            stripe_payment_intent=payment_intent,
            amount=order.total_amount,
            currency=settings.CURRENCY_CODE,
            status=Payment.STATUS_SUCCEEDED,
        )
