from django.db import transaction
from products.models import Product
from .models import Cart, CartItem


def _ensure_session_key(request) -> str:
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_or_create_cart(request) -> Cart:
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    session_key = _ensure_session_key(request)
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def get_existing_cart(request):
    if request.user.is_authenticated:
        return Cart.objects.filter(user=request.user).prefetch_related("items__product").first()
    session_key = request.session.session_key
    if not session_key:
        return None
    return Cart.objects.filter(session_key=session_key, user=None).prefetch_related("items__product").first()


@transaction.atomic
def add_to_cart(request, product: Product, quantity: int = 1) -> tuple[bool, str]:
    product = Product.objects.select_for_update().filter(pk=product.pk).first()
    if not product or not product.is_active:
        return False, "Ce produit n'est plus disponible."
    if product.stock <= 0:
        return False, "Ce produit est actuellement en rupture de stock."
    if quantity < 1:
        return False, "La quantité doit être d'au moins 1."

    cart = get_or_create_cart(request)
    item, created = CartItem.objects.select_for_update().get_or_create(
        cart=cart, product=product, defaults={"quantity": 0}
    )
    new_quantity = item.quantity + quantity
    if new_quantity > product.stock:
        if created:
            item.delete()
        return False, f"Stock insuffisant : seulement {product.stock} exemplaire(s) disponible(s)."
    item.quantity = new_quantity
    item.save()
    return True, f"« {product.name} » ajouté à votre panier."


def update_cart_item(request, item_id: int, quantity: int) -> tuple[bool, str]:
    cart = get_existing_cart(request)
    if not cart:
        return False, "Panier introuvable."
    item = cart.items.select_related("product").filter(pk=item_id).first()
    if not item:
        return False, "Article introuvable dans votre panier."
    if quantity <= 0:
        name = item.product.name
        item.delete()
        return True, f"« {name} » retiré du panier."
    if not item.product.is_active:
        name = item.product.name
        item.delete()
        return False, f"« {name} » n'est plus disponible et a été retiré du panier."
    if quantity > item.product.stock:
        return False, f"Stock insuffisant : maximum {item.product.stock} exemplaire(s) disponible(s)."
    item.quantity = quantity
    item.save()
    return True, "Quantité mise à jour."


def remove_from_cart(request, item_id: int) -> tuple[bool, str]:
    cart = get_existing_cart(request)
    if not cart:
        return False, "Panier introuvable."
    item = cart.items.select_related("product").filter(pk=item_id).first()
    if not item:
        return False, "Article introuvable."
    name = item.product.name
    item.delete()
    return True, f"« {name} » supprimé du panier."


@transaction.atomic
def merge_guest_cart_into_user_cart(session_key: str, user) -> None:
    if not session_key or not user or not user.is_authenticated:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user=None).prefetch_related("items__product").first()
    if not guest_cart:
        return
    user_cart, _ = Cart.objects.get_or_create(user=user)
    for guest_item in guest_cart.items.all():
        product = guest_item.product
        if not product.is_active or product.stock <= 0:
            continue
        user_item, created = CartItem.objects.get_or_create(cart=user_cart, product=product, defaults={"quantity": 0})
        merged_qty = min(user_item.quantity + guest_item.quantity, product.stock)
        if merged_qty > 0:
            user_item.quantity = merged_qty
            user_item.save()
        elif created:
            user_item.delete()
    guest_cart.delete()
