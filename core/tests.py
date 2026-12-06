from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from accounts.models import Address, User
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem
from products.models import Brand, Category, Product
from reviews.models import Review


class ShopEasyFullStackTests(TestCase):
    """Suite de tests automatisés couvrant comptes, catalogue, panier, commandes, avis et permissions."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@test.com", password="Password123!", first_name="Admin", last_name="Test"
        )
        self.user = User.objects.create_user(
            email="client@test.com", password="Password123!", first_name="Alice", last_name="Dupont"
        )
        self.other_user = User.objects.create_user(
            email="other@test.com", password="Password123!", first_name="Bob", last_name="Martin"
        )
        self.category = Category.objects.create(name="Électronique")
        self.brand = Brand.objects.create(name="AeroTech")
        self.product = Product.objects.create(
            name="Casque Pro",
            sku="TEST-001",
            category=self.category,
            brand=self.brand,
            description="Casque haute fidélité",
            price=Decimal("200.00"),
            promo_price=Decimal("150.00"),
            stock=5,
        )
        self.out_of_stock = Product.objects.create(
            name="Produit Épuisé",
            sku="TEST-002",
            category=self.category,
            brand=self.brand,
            description="Indisponible",
            price=Decimal("50.00"),
            stock=0,
        )
        self.address = Address.objects.create(
            user=self.user,
            label="Domicile",
            full_name="Alice Dupont",
            phone="0600000000",
            street_address="10 Rue de Rivoli",
            city="Paris",
            postal_code="75001",
            country="France",
            is_default=True,
        )

    def test_auth_register_and_login(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Nina",
                "last_name": "Moreau",
                "email": "nina@test.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(email="nina@test.com").exists())

    def test_catalog_search_and_detail(self):
        resp = self.client.get(reverse("products:catalog"), {"q": "Casque"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Casque Pro")
        detail = self.client.get(self.product.get_absolute_url())
        self.assertEqual(detail.status_code, 200)

    def test_cart_add_stock_limit_and_merge_on_login(self):
        # Ajout visiteur
        resp = self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 2})
        self.assertEqual(resp.status_code, 302)

        # Produit hors stock refusé
        self.client.post(reverse("cart:add", args=[self.out_of_stock.pk]), {"quantity": 1})
        self.assertEqual(CartItem.objects.filter(product=self.out_of_stock).count(), 0)

        # Connexion -> fusion du panier visiteur dans le panier client
        self.client.post(
            reverse("accounts:login"),
            {"email": "client@test.com", "password": "Password123!"},
        )
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(user_cart.total_items, 2)

    def test_order_creation_idempotency_stock_and_cancel(self):
        self.client.force_login(self.user)
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 2})

        # Checkout avec clé d'idempotence
        payload = {
            "address_id": str(self.address.pk),
            "shipping_method": Order.SHIPPING_STANDARD,
            "payment_method": Order.PAYMENT_COD,
            "idempotency_key": "idem-key-12345",
        }
        resp = self.client.post(reverse("orders:checkout"), payload)
        self.assertEqual(resp.status_code, 302)

        order = Order.objects.get(user=self.user)
        # Prix recalculé côté serveur : 2 * 150.00 = 300.00 €, livraison gratuite (>= 100 €)
        self.assertEqual(order.subtotal, Decimal("300.00"))
        self.assertEqual(order.total_amount, Decimal("300.00"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        # Isolation : un autre client ne peut pas voir cette commande
        self.client.force_login(self.other_user)
        resp_other = self.client.get(reverse("orders:detail", args=[order.order_number]))
        self.assertEqual(resp_other.status_code, 404)

        # Annulation par le propriétaire -> stock restauré
        self.client.force_login(self.user)
        self.client.post(reverse("orders:cancel", args=[order.order_number]))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCELLED)
        self.assertEqual(self.product.stock, 5)

    def test_review_requires_delivered_order_and_unique(self):
        self.client.force_login(self.user)
        # Sans commande livrée -> refusé
        self.client.post(
            reverse("reviews:create", args=[self.product.pk]),
            {"rating": 5, "title": "Top", "comment": "Super produit"},
        )
        self.assertEqual(Review.objects.count(), 0)

        # Avec commande livrée -> accepté une seule fois
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_DELIVERED,
            shipping_full_name="Alice",
            shipping_phone="0600000000",
            shipping_street="10 Rue de Rivoli",
            shipping_city="Paris",
            shipping_postal_code="75001",
            subtotal=Decimal("150.00"),
            total_amount=Decimal("150.00"),
        )
        OrderItem.objects.create(
            order=order, product=self.product, product_name=self.product.name,
            unit_price=Decimal("150.00"), quantity=1, line_total=Decimal("150.00"),
        )
        self.client.post(
            reverse("reviews:create", args=[self.product.pk]),
            {"rating": 5, "title": "Top", "comment": "Super produit"},
        )
        self.assertEqual(Review.objects.count(), 1)

        # Deuxième avis bloqué
        self.client.post(
            reverse("reviews:create", args=[self.product.pk]),
            {"rating": 4, "title": "Doublon", "comment": "Encore"},
        )
        self.assertEqual(Review.objects.count(), 1)

    def test_dashboard_permissions(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp.status_code, 302)  # Redirigé car non-staff

        self.client.force_login(self.admin)
        resp_admin = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp_admin.status_code, 200)
