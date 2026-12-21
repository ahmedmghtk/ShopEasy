from decimal import Decimal, InvalidOperation
from django.core.paginator import Paginator
from django.db.models import Avg, Case, Count, F, FloatField, Q, Value, When
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, render
from reviews.forms import ReviewForm
from reviews.services import can_user_review_product
from .models import Brand, Category, Product


def catalog_view(request):
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category", "brand")
        .annotate(
            effective_price_db=Case(
                When(promo_price__gt=0, promo_price__lt=F("price"), then="promo_price"),
                default="price",
            ),
            avg_rating_db=Coalesce(
                Avg("reviews__rating", filter=Q(reviews__is_approved=True)),
                Value(0.0),
                output_field=FloatField(),
            ),
            reviews_total_db=Count("reviews", filter=Q(reviews__is_approved=True)),
        )
    )

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(brand__name__icontains=query)
            | Q(category__name__icontains=query)
        )

    category_slug = request.GET.get("category", "").strip()
    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug, is_active=True).first()
        if active_category:
            products = products.filter(category=active_category)

    brand_slug = request.GET.get("brand", "").strip()
    active_brand = None
    if brand_slug:
        active_brand = Brand.objects.filter(slug=brand_slug, is_active=True).first()
        if active_brand:
            products = products.filter(brand=active_brand)

    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    if min_price:
        try:
            min_val = Decimal(min_price.replace(",", "."))
            if min_val >= 0:
                products = products.filter(effective_price_db__gte=min_val)
            else:
                min_price = ""
        except InvalidOperation:
            min_price = ""
    if max_price:
        try:
            max_val = Decimal(max_price.replace(",", "."))
            if max_val >= 0:
                products = products.filter(effective_price_db__lte=max_val)
            else:
                max_price = ""
        except InvalidOperation:
            max_price = ""

    in_stock_only = request.GET.get("in_stock") == "1"
    if in_stock_only:
        products = products.filter(stock__gt=0)

    promo_only = request.GET.get("promo") == "1"
    if promo_only:
        products = products.filter(
            promo_price__isnull=False,
            promo_price__gt=0,
            promo_price__lt=F("price"),
        )

    sort = request.GET.get("sort", "newest")
    sort_mapping = {
        "newest": "-created_at",
        "price_asc": "effective_price_db",
        "price_desc": "-effective_price_db",
        "popular": "-sales_count",
        "rating": "-avg_rating_db",
    }
    products = products.order_by(sort_mapping.get(sort, "-created_at"))

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = Category.objects.filter(is_active=True).annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    )
    brands = Brand.objects.filter(is_active=True).annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    )

    query_params = request.GET.copy()
    query_params.pop("page", None)
    filter_querystring = query_params.urlencode()

    return render(
        request,
        "products/catalog.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "brands": brands,
            "active_category": active_category,
            "active_brand": active_brand,
            "query": query,
            "min_price": min_price,
            "max_price": max_price,
            "in_stock_only": in_stock_only,
            "promo_only": promo_only,
            "sort": sort,
            "total_results": paginator.count,
            "filter_querystring": filter_querystring,
        },
    )


def product_detail_view(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category", "brand").prefetch_related("gallery"),
        slug=slug,
        is_active=True,
    )
    Product.objects.filter(pk=product.pk).update(views_count=F("views_count") + 1)

    reviews = product.reviews.filter(is_approved=True).select_related("user")
    can_review, review_reason = can_user_review_product(request.user, product)
    review_form = ReviewForm() if can_review else None
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .select_related("category", "brand")[:4]
    )

    total_reviews = reviews.count()
    rating_breakdown = []
    for star in range(5, 0, -1):
        count = reviews.filter(rating=star).count()
        pct = int(round((count / total_reviews) * 100)) if total_reviews else 0
        rating_breakdown.append({"star": star, "count": count, "percent": pct})

    return render(
        request,
        "products/detail.html",
        {
            "product": product,
            "reviews": reviews,
            "can_review": can_review,
            "review_reason": review_reason,
            "review_form": review_form,
            "related_products": related_products,
            "rating_breakdown": rating_breakdown,
        },
    )
