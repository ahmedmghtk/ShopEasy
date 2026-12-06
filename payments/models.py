from django.db import models
from orders.models import Order


class Payment(models.Model):
    STATUS_PENDING = "pending"
    STATUS_SUCCEEDED = "succeeded"
    STATUS_FAILED = "failed"
    STATUS_REFUNDED = "refunded"

    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_SUCCEEDED, "Réussi"),
        (STATUS_FAILED, "Échoué"),
        (STATUS_REFUNDED, "Remboursé"),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments", verbose_name="Commande")
    provider = models.CharField("Prestataire", max_length=30, default="stripe")
    stripe_session_id = models.CharField("ID Session Stripe", max_length=255, blank=True, db_index=True)
    stripe_payment_intent = models.CharField("ID PaymentIntent Stripe", max_length=255, blank=True)
    amount = models.DecimalField("Montant (€)", max_digits=10, decimal_places=2)
    currency = models.CharField("Devise", max_length=10, default="eur")
    status = models.CharField("Statut", max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Paiement {self.order.order_number} ({self.get_status_display()})"
