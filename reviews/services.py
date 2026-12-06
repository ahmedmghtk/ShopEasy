from orders.models import Order, OrderItem
from .models import Review


def has_user_received_product(user, product) -> bool:
    if not user or not user.is_authenticated:
        return False
    return OrderItem.objects.filter(
        order__user=user,
        order__status=Order.STATUS_DELIVERED,
        product=product,
    ).exists()


def can_user_review_product(user, product) -> tuple[bool, str]:
    """Un client peut laisser un seul avis, uniquement après avoir reçu le produit."""
    if not user or not user.is_authenticated:
        return False, "Connectez-vous pour laisser un avis après réception de votre commande."
    if Review.objects.filter(user=user, product=product).exists():
        return False, "Vous avez déjà publié un avis pour ce produit."
    if not has_user_received_product(user, product):
        return False, "Seuls les clients ayant reçu ce produit (commande livrée) peuvent publier un avis."
    return True, ""
