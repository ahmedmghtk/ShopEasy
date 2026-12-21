from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from orders.models import Order
from .services import create_stripe_checkout_session, is_stripe_configured, mark_order_paid


@login_required
def create_stripe_checkout_view(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related("items"), order_number=order_number, user=request.user)
    if order.status == Order.STATUS_CANCELLED:
        messages.error(request, "Impossible de payer une commande annulée.")
        return redirect("orders:detail", order_number=order.order_number)

    if order.is_paid:
        messages.info(request, "Cette commande est déjà payée.")
        return redirect("orders:confirmation", order_number=order.order_number)

    if not is_stripe_configured():
        return render(request, "payments/stripe_not_configured.html", {"order": order})

    base_url = settings.SITE_URL.rstrip("/")
    success_url = f"{base_url}{reverse('payments:stripe_success', args=[order.order_number])}?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{base_url}{reverse('payments:stripe_cancel', args=[order.order_number])}"

    try:
        session = create_stripe_checkout_session(order, success_url, cancel_url)
        return redirect(session.url, permanent=False)
    except Exception as exc:
        messages.error(request, f"Erreur lors de l'initialisation Stripe : {exc}")
        return redirect("orders:detail", order_number=order.order_number)


@login_required
def stripe_success_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    session_id = request.GET.get("session_id", "").strip()

    if order.is_paid:
        messages.success(request, f"Paiement confirmé ! Merci pour votre commande {order.order_number}.")
        return redirect("orders:confirmation", order_number=order.order_number)

    if not is_stripe_configured():
        messages.warning(
            request,
            "Stripe n'est pas configuré : le paiement n'a pas pu être vérifié automatiquement.",
        )
        return redirect("orders:detail", order_number=order.order_number)

    if not session_id:
        messages.warning(
            request,
            "Identifiant de session Stripe manquant. Si vous avez payé, le statut sera mis à jour dès réception de la confirmation.",
        )
        return redirect("orders:detail", order_number=order.order_number)

    try:
        import stripe
        stripe.api_key = settings.STRIPE_SECRET_KEY
        session = stripe.checkout.Session.retrieve(session_id)
        metadata_order = (session.get("metadata") or {}).get("order_number")
        if metadata_order != order.order_number:
            messages.error(request, "Session de paiement invalide pour cette commande.")
            return redirect("orders:detail", order_number=order.order_number)
        if session.get("payment_status") == "paid":
            mark_order_paid(order, session_id=session_id, payment_intent=session.get("payment_intent", ""))
            messages.success(request, f"Paiement reçu ! Merci pour votre commande {order.order_number}.")
            return redirect("orders:confirmation", order_number=order.order_number)
        messages.info(
            request,
            "Votre paiement est en cours de validation. Le statut de votre commande sera mis à jour automatiquement.",
        )
    except Exception:
        messages.warning(
            request,
            "Impossible de vérifier le paiement auprès de Stripe pour le moment. Réessayez dans quelques instants.",
        )
    return redirect("orders:detail", order_number=order.order_number)


@login_required
def stripe_cancel_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    messages.warning(request, "Le paiement en ligne a été annulé. Vous pouvez réessayer depuis votre commande.")
    return redirect("orders:detail", order_number=order.order_number)


@csrf_exempt
@require_POST
def stripe_webhook_view(request):
    """Endpoint webhook Stripe avec vérification stricte de la signature cryptographique."""
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    webhook_secret = settings.STRIPE_WEBHOOK_SECRET

    if not webhook_secret:
        return HttpResponseBadRequest("Webhook Stripe non configuré.")

    try:
        import stripe
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except ValueError:
        return HttpResponseBadRequest("Payload JSON invalide.")
    except stripe.SignatureVerificationError:
        return HttpResponseBadRequest("Signature webhook Stripe invalide.")
    except Exception:
        return HttpResponseBadRequest("Erreur lors de la vérification du webhook Stripe.")

    if event.get("type") == "checkout.session.completed":
        session = event["data"]["object"]
        order_number = (session.get("metadata") or {}).get("order_number")
        if order_number and session.get("payment_status") == "paid":
            order = Order.objects.filter(order_number=order_number).first()
            if order:
                mark_order_paid(
                    order,
                    session_id=session.get("id", ""),
                    payment_intent=session.get("payment_intent", ""),
                )

    return HttpResponse(status=200)
