from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from products.models import Product
from .forms import ReviewForm
from .services import can_user_review_product


@login_required
@require_POST
def create_review_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    allowed, reason = can_user_review_product(request.user, product)
    if not allowed:
        messages.error(request, reason)
        return redirect("products:detail", slug=product.slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.user = request.user
        review.product = product
        try:
            review.save()
            messages.success(request, "Merci ! Votre avis a bien été publié.")
        except IntegrityError:
            messages.error(request, "Vous avez déjà publié un avis pour ce produit.")
    else:
        messages.error(request, "Veuillez vérifier les champs de votre avis.")
    return redirect("products:detail", slug=product.slug)
