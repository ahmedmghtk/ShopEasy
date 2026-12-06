from .services import get_existing_cart


def cart_summary(request):
    try:
        cart = get_existing_cart(request)
        if cart:
            return {"cart_count": cart.total_items, "cart_subtotal": cart.subtotal}
    except Exception:
        pass
    return {"cart_count": 0, "cart_subtotal": 0}
