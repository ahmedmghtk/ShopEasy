import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from products.models import Product


class Order(models.Model):
    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_PREPARING = "preparing"
    STATUS_SHIPPED = "shipped"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_CONFIRMED, "Confirmée"),
        (STATUS_PREPARING, "En préparation"),
        (STATUS_SHIPPED, "Expédiée"),
        (STATUS_DELIVERED, "Livrée"),
        (STATUS_CANCELLED, "Annulée"),
    ]

    SHIPPING_STANDARD = "standard"
    SHIPPING_EXPRESS = "express"
    SHIPPING_CHOICES = [
        (SHIPPING_STANDARD, "Livraison Standard (3-5 jours ouvrés)"),
        (SHIPPING_EXPRESS, "Livraison Express (24-48h)"),
    ]

    PAYMENT_COD = "cod"
    PAYMENT_STRIPE = "stripe"
    PAYMENT_METHOD_CHOICES = [
        (PAYMENT_COD, "Paiement à la livraison"),
        (PAYMENT_STRIPE, "Paiement en ligne sécurisé (Stripe)"),
    ]

    order_number = models.CharField("Numéro de commande", max_length=32, unique=True, editable=False)
    idempotency_key = models.CharField("Clé d'idempotence", max_length=64, unique=True, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders", verbose_name="Client")
    status = models.CharField("Statut", max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    shipping_method = models.CharField("Mode de livraison", max_length=20, choices=SHIPPING_CHOICES, default=SHIPPING_STANDARD)
    payment_method = models.CharField("Mode de paiement", max_length=20, choices=PAYMENT_METHOD_CHOICES, default=PAYMENT_COD)
    is_paid = models.BooleanField("Payée", default=False)
    paid_at = models.DateTimeField("Date de paiement", null=True, blank=True)

    shipping_full_name = models.CharField("Destinataire", max_length=150)
    shipping_phone = models.CharField("Téléphone", max_length=30)
    shipping_street = models.CharField("Adresse", max_length=255)
    shipping_apartment = models.CharField("Complément", max_length=100, blank=True)
    shipping_city = models.CharField("Ville", max_length=100)
    shipping_postal_code = models.CharField("Code postal", max_length=20)
    shipping_country = models.CharField("Pays", max_length=100, default="France")
    notes = models.TextField("Instructions", blank=True)

    subtotal = models.DecimalField("Sous-total (€)", max_digits=10, decimal_places=2, default=Decimal("0.00"))
    shipping_cost = models.DecimalField("Frais de livraison (€)", max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField("Total TTC (€)", max_digits=10, decimal_places=2, default=Decimal("0.00"))

    created_at = models.DateTimeField("Date de commande", auto_now_add=True)
    updated_at = models.DateTimeField("Dernière mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Commande"
        verbose_name_plural = "Commandes"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Commande {self.order_number}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"SE-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    @property
    def can_be_cancelled(self) -> bool:
        return self.status in {self.STATUS_PENDING, self.STATUS_CONFIRMED, self.STATUS_PREPARING}

    @property
    def status_badge_class(self) -> str:
        return {
            self.STATUS_PENDING: "se-badge se-badge-pending",
            self.STATUS_CONFIRMED: "se-badge se-badge-confirmed",
            self.STATUS_PREPARING: "se-badge se-badge-preparing",
            self.STATUS_SHIPPED: "se-badge se-badge-shipped",
            self.STATUS_DELIVERED: "se-badge se-badge-delivered",
            self.STATUS_CANCELLED: "se-badge se-badge-cancelled",
        }.get(self.status, "se-badge se-badge-neutral")

    @property
    def status_step_index(self) -> int:
        steps = [
            self.STATUS_PENDING,
            self.STATUS_CONFIRMED,
            self.STATUS_PREPARING,
            self.STATUS_SHIPPED,
            self.STATUS_DELIVERED,
        ]
        return steps.index(self.status) if self.status in steps else -1


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="Commande")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items", verbose_name="Produit")
    product_name = models.CharField("Nom du produit", max_length=200)
    unit_price = models.DecimalField("Prix unitaire (€)", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("Quantité", default=1)
    line_total = models.DecimalField("Total ligne (€)", max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Article commandé"
        verbose_name_plural = "Articles commandés"

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"
