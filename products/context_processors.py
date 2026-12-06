from .models import Category


def nav_categories(request):
    try:
        categories = Category.objects.filter(is_active=True)[:8]
    except Exception:
        categories = []
    return {"nav_categories": categories}
