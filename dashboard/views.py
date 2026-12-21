from decimal import Decimal
from django.conf import settings
from django.contrib import messages
from django.db.models import Count, ProtectedError, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import User
from orders.models import Order, OrderItem
from orders.services import cancel_order
from products.models import Brand, Category, Product
from reviews.models import Review
from .decorators import admin_required
from .forms import BrandForm, CategoryForm, ProductForm


@admin_required
def overview_view(request):
    valid_orders = Order.objects.exclude(status=Order.STATUS_CANCELLED)
    revenue = valid_orders.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
    total_orders = Order.objects.count()
    total_sales_units = (
        OrderItem.objects.exclude(order__status=Order.STATUS_CANCELLED).aggregate(qty=Sum("quantity"))["qty"] or 0
    )
    total_customers = User.objects.filter(is_staff=False).count()

    top_products = Product.objects.select_related("category", "brand").order_by("-sales_count")[:6]
    low_stock_products = Product.objects.filter(stock__lte=settings.LOW_STOCK_THRESHOLD).order_by("stock")[:8]
    recent_orders = Order.objects.select_related("user").order_by("-created_at")[:8]

    return render(
        request,
        "dashboard/overview.html",
        {
            "revenue": revenue,
            "total_orders": total_orders,
            "total_sales_units": total_sales_units,
            "total_customers": total_customers,
            "top_products": top_products,
            "low_stock_products": low_stock_products,
            "recent_orders": recent_orders,
            "low_stock_threshold": settings.LOW_STOCK_THRESHOLD,
        },
    )


@admin_required
def product_list_view(request):
    q = request.GET.get("q", "").strip()
    products = Product.objects.select_related("category", "brand").order_by("-created_at")
    if q:
        products = products.filter(Q(name__icontains=q) | Q(sku__icontains=q))
    return render(request, "dashboard/product_list.html", {"products": products, "q": q})


@admin_required
def product_create_view(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Produit créé avec succès.")
            return redirect("dashboard:products")
    else:
        form = ProductForm()
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Ajouter un produit"})


@admin_required
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Produit mis à jour.")
            return redirect("dashboard:products")
    else:
        form = ProductForm(instance=product)
    return render(request, "dashboard/product_form.html", {"form": form, "title": f"Modifier : {product.name}"})


@admin_required
@require_POST
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        product.delete()
        messages.success(request, "Produit supprimé.")
    except ProtectedError:
        product.is_active = False
        product.save(update_fields=["is_active"])
        messages.warning(request, "Produit lié à des commandes existantes : il a été désactivé.")
    return redirect("dashboard:products")


@admin_required
def stock_management_view(request):
    products = Product.objects.select_related("category", "brand").order_by("stock", "name")
    return render(
        request,
        "dashboard/stocks.html",
        {"products": products, "low_stock_threshold": settings.LOW_STOCK_THRESHOLD},
    )


@admin_required
@require_POST
def stock_update_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        new_stock = int(request.POST.get("stock", product.stock))
        if new_stock < 0:
            raise ValueError
        product.stock = new_stock
        product.save(update_fields=["stock", "updated_at"])
        messages.success(request, f"Stock de « {product.name} » mis à jour ({new_stock}).")
    except ValueError:
        messages.error(request, "Valeur de stock invalide.")
    return redirect("dashboard:stocks")


@admin_required
def categories_brands_view(request):
    cat_form = CategoryForm()
    brand_form = BrandForm()
    if request.method == "POST":
        if "submit_category" in request.POST:
            cat_form = CategoryForm(request.POST, request.FILES)
            if cat_form.is_valid():
                cat_form.save()
                messages.success(request, "Catégorie ajoutée.")
                return redirect("dashboard:categories_brands")
        elif "submit_brand" in request.POST:
            brand_form = BrandForm(request.POST, request.FILES)
            if brand_form.is_valid():
                brand_form.save()
                messages.success(request, "Marque ajoutée.")
                return redirect("dashboard:categories_brands")

    categories = Category.objects.annotate(product_count=Count("products"))
    brands = Brand.objects.annotate(product_count=Count("products"))
    return render(
        request,
        "dashboard/categories_brands.html",
        {"categories": categories, "brands": brands, "cat_form": cat_form, "brand_form": brand_form},
    )


@admin_required
@require_POST
def category_delete_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    try:
        category.delete()
        messages.success(request, "Catégorie supprimée.")
    except ProtectedError:
        messages.error(request, "Impossible de supprimer une catégorie contenant des produits.")
    return redirect("dashboard:categories_brands")


@admin_required
@require_POST
def brand_delete_view(request, pk):
    brand = get_object_or_404(Brand, pk=pk)
    try:
        brand.delete()
        messages.success(request, "Marque supprimée.")
    except ProtectedError:
        messages.error(request, "Impossible de supprimer une marque liée à des produits.")
    return redirect("dashboard:categories_brands")


@admin_required
def order_list_view(request):
    status_filter = request.GET.get("status", "").strip()
    orders = Order.objects.select_related("user").prefetch_related("items").order_by("-created_at")
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(
        request,
        "dashboard/orders.html",
        {"orders": orders, "status_choices": Order.STATUS_CHOICES, "status_filter": status_filter},
    )


@admin_required
@require_POST
def order_status_update_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    new_status = request.POST.get("status")
    valid_statuses = {choice[0] for choice in Order.STATUS_CHOICES}
    if new_status not in valid_statuses:
        messages.error(request, "Statut invalide.")
        return redirect("dashboard:orders")

    if new_status == Order.STATUS_CANCELLED and order.status != Order.STATUS_CANCELLED:
        ok, msg = cancel_order(order, force_admin=True)
        messages.success(request, msg) if ok else messages.error(request, msg)
    elif order.status == Order.STATUS_CANCELLED and new_status != Order.STATUS_CANCELLED:
        messages.error(
            request,
            "Impossible de réactiver une commande déjà annulée (le stock a déjà été restitué).",
        )
    else:
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Statut de {order.order_number} passé à « {order.get_status_display()} ».")
    return redirect("dashboard:orders")


@admin_required
def customer_list_view(request):
    valid_order_filter = ~Q(orders__status=Order.STATUS_CANCELLED)
    customers = (
        User.objects.filter(is_staff=False)
        .annotate(
            order_count=Count("orders", filter=valid_order_filter),
            total_spent=Sum("orders__total_amount", filter=valid_order_filter),
        )
        .order_by("-date_joined")
    )
    return render(request, "dashboard/customers.html", {"customers": customers})


@admin_required
def review_list_view(request):
    reviews = Review.objects.select_related("product", "user").order_by("-created_at")
    return render(request, "dashboard/reviews.html", {"reviews": reviews})


@admin_required
@require_POST
def review_toggle_view(request, pk):
    review = get_object_or_404(Review, pk=pk)
    review.is_approved = not review.is_approved
    review.save(update_fields=["is_approved"])
    messages.info(request, "Visibilité de l'avis mise à jour.")
    return redirect("dashboard:reviews")


@admin_required
@require_POST
def review_delete_view(request, pk):
    review = get_object_or_404(Review, pk=pk)
    review.delete()
    messages.success(request, "Avis supprimé.")
    return redirect("dashboard:reviews")
