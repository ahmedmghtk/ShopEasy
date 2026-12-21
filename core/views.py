from django.db.models import Count, F, Q
from django.shortcuts import render
from products.models import Brand, Category, Product


def home_view(request):
    featured_products = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category", "brand")[:8]
    )
    promo_products = (
        Product.objects.filter(
            is_active=True,
            promo_price__isnull=False,
            promo_price__gt=0,
            promo_price__lt=F("price"),
        )
        .select_related("category", "brand")[:4]
    )
    best_sellers = (
        Product.objects.filter(is_active=True)
        .select_related("category", "brand")
        .order_by("-sales_count")[:4]
    )
    categories = Category.objects.filter(is_active=True).annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    )[:6]
    brands = Brand.objects.filter(is_active=True)[:8]

    return render(
        request,
        "core/home.html",
        {
            "featured_products": featured_products,
            "promo_products": promo_products,
            "best_sellers": best_sellers,
            "categories": categories,
            "brands": brands,
        },
    )


def about_view(request):
    return render(request, "core/about.html")


def contact_view(request):
    return render(request, "core/contact.html")
