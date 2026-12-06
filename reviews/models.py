from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from products.models import Product


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews", verbose_name="Produit")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews", verbose_name="Client")
    rating = models.PositiveSmallIntegerField(
        "Note (1 à 5)", validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField("Titre (optionnel)", max_length=120, blank=True)
    comment = models.TextField("Commentaire")
    is_approved = models.BooleanField("Publié", default=True)
    created_at = models.DateTimeField("Date de publication", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Avis client"
        verbose_name_plural = "Avis clients"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="unique_user_product_review")
        ]

    def __str__(self):
        return f"{self.user.display_name} — {self.product.name} ({self.rating}/5)"
