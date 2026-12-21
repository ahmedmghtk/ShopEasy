from decimal import Decimal
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F, Value
from django.db.models.functions import Greatest
from accounts.models import Address
from cart.models import Cart
from products.models import Product
from .models import Order, OrderItem


class OrderCreationError(Exception):
    pass


def calculate_shipping_cost(subtotal: Decimal, shipping_method: str) -> Decimal:
    if shipping_method == Order.SHIPPING_EXPRESS:
        return Decimal(str(settings.EXPRESS_SHIPPING_COST))
    if subtotal >= Decimal(str(settings.FREE_SHIPPING_THRESHOLD)):
        return Decimal("0.00")
    return Decimal(str(settings.STANDARD_SHIPPING_COST))


@transaction.atomic
def create_order_from_cart(user, cart: Cart, cleaned_data: dict) -> Order:
    idempotency_key = cleaned_data.get("idempotency_key")
    if idempotency_key:
        existing = Order.objects.filter(idempotency_key=idempotency_key, user=user).first()
        if existing:
            return existing

    cart_items = list(cart.items.select_related("product").all())
    if not cart_items:
        raise OrderCreationError("Votre panier est vide.")

    locked_products = {
        p.pk: p for p in Product.objects.select_for_update().filter(pk__in=[ci.product_id for ci in cart_items])
    }

    subtotal = Decimal("0.00")
    validated_lines = []
    for ci in cart_items:
        product = locked_products.get(ci.product_id)
        if not product or not product.is_active:
            raise OrderCreationError(f"Le produit « {ci.product.name} » n'est plus disponible.")
        if product.stock <= 0:
            raise OrderCreationError(f"Le produit « {product.name} » est en rupture de stock.")
        if ci.quantity > product.stock:
            raise OrderCreationError(f"Stock insuffisant pour « {product.name} » ({product.stock} restant(s)).")
        unit_price = product.effective_price
        line_total = unit_price * ci.quantity
        subtotal += line_total
        validated_lines.append((product, ci.quantity, unit_price, line_total))

    if cleaned_data.get("use_new_address"):
        shipping_data = {
            "shipping_full_name": cleaned_data["shipping_full_name"],
            "shipping_phone": cleaned_data["shipping_phone"],
            "shipping_street": cleaned_data["shipping_street"],
            "shipping_apartment": cleaned_data.get("shipping_apartment", ""),
            "shipping_city": cleaned_data["shipping_city"],
            "shipping_postal_code": cleaned_data["shipping_postal_code"],
            "shipping_country": cleaned_data.get("shipping_country") or "France",
        }
        if cleaned_data.get("save_address"):
            Address.objects.create(
                user=user,
                label="Livraison",
                full_name=shipping_data["shipping_full_name"],
                phone=shipping_data["shipping_phone"],
                street_address=shipping_data["shipping_street"],
                apartment=shipping_data["shipping_apartment"],
                city=shipping_data["shipping_city"],
                postal_code=shipping_data["shipping_postal_code"],
                country=shipping_data["shipping_country"],
                is_default=not user.addresses.exists(),
            )
    else:
        addr = cleaned_data["selected_address"]
        shipping_data = {
            "shipping_full_name": addr.full_name,
            "shipping_phone": addr.phone,
            "shipping_street": addr.street_address,
            "shipping_apartment": addr.apartment,
            "shipping_city": addr.city,
            "shipping_postal_code": addr.postal_code,
            "shipping_country": addr.country,
        }

    shipping_cost = calculate_shipping_cost(subtotal, cleaned_data["shipping_method"])
    order = Order.objects.create(
        user=user,
        idempotency_key=idempotency_key,
        status=Order.STATUS_PENDING,
        shipping_method=cleaned_data["shipping_method"],
        payment_method=cleaned_data["payment_method"],
        notes=cleaned_data.get("notes", ""),
        subtotal=subtotal,
        shipping_cost=shipping_cost,
        total_amount=subtotal + shipping_cost,
        **shipping_data,
    )

    for product, qty, unit_price, line_total in validated_lines:
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            unit_price=unit_price,
            quantity=qty,
            line_total=line_total,
        )
        Product.objects.filter(pk=product.pk).update(
            stock=F("stock") - qty,
            sales_count=F("sales_count") + qty,
        )

    cart.items.all().delete()
    send_order_confirmation_email(order)
    return order


@transaction.atomic
def cancel_order(order: Order, force_admin: bool = False) -> tuple[bool, str]:
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status == Order.STATUS_CANCELLED:
        return False, "Cette commande est déjà annulée."
    if not force_admin and not order.can_be_cancelled:
        return False, "Impossible d'annuler une commande déjà expédiée ou livrée."

    items = list(order.items.select_related("product").all())
    list(Product.objects.select_for_update().filter(pk__in=[i.product_id for i in items]))
    for item in items:
        Product.objects.filter(pk=item.product_id).update(
            stock=F("stock") + item.quantity,
            sales_count=Greatest(F("sales_count") - item.quantity, Value(0)),
        )

    order.status = Order.STATUS_CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return True, f"La commande {order.order_number} a été annulée et le stock a été restauré."


def send_order_confirmation_email(order: Order) -> None:
    try:
        lines = [
            f"Bonjour {order.shipping_full_name},",
            "",
            f"Merci pour votre commande {order.order_number} sur ShopEasy !",
            f"Statut : {order.get_status_display()}",
            f"Total TTC : {order.total_amount:.2f} €",
            "",
            "L'équipe ShopEasy",
        ]
        send_mail(
            subject=f"Confirmation de commande {order.order_number} — ShopEasy",
            message="\n".join(lines),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=True,
        )
    except Exception:
        pass
