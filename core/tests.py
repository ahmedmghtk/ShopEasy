from decimal import Decimal
from unittest.mock import MagicMock, patch
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import Address, User
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem
from orders.services import cancel_order
from payments.models import Payment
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
        # Visiteur redirigé vers login avec paramètre next
        resp_anon = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn("next=", resp_anon.url)

        self.client.force_login(self.user)
        resp = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp.status_code, 302)  # Redirigé car non-staff

        self.client.force_login(self.admin)
        resp_admin = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(resp_admin.status_code, 200)

    def test_pages_render_without_conflict_markers(self):
        self.client.force_login(self.user)
        for url in [
            reverse("core:home"),
            reverse("core:about"),
            reverse("core:contact"),
            reverse("products:catalog"),
            self.product.get_absolute_url(),
            reverse("cart:detail"),
            reverse("accounts:profile"),
            reverse("accounts:address_list"),
            reverse("orders:list"),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, msg=f"Échec sur {url}")
            self.assertNotContains(resp, "<<<<<<<")
            self.assertNotContains(resp, ">>>>>>>")

    def test_open_redirect_protection(self):
        resp = self.client.post(
            reverse("accounts:login"),
            {"email": "client@test.com", "password": "Password123!", "next": "//evil.example.com"},
        )
        self.assertRedirects(resp, reverse("core:home"))

    def test_catalog_pagination_preserves_filters(self):
        for i in range(14):
            Product.objects.create(
                name=f"Gadget {i}",
                sku=f"GAD-{i:03d}",
                category=self.category,
                brand=self.brand,
                description="Article de test",
                price=Decimal("20.00"),
                promo_price=Decimal("10.00"),
                stock=10,
            )
        resp = self.client.get(
            reverse("products:catalog"),
            {"category": self.category.slug, "promo": "1", "sort": "price_asc"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, f"category={self.category.slug}")
        self.assertContains(resp, "promo=1")
        self.assertContains(resp, "page=2")

    def test_cart_invalid_quantity_rejected_and_ajax_add(self):
        resp = self.client.post(
            reverse("cart:add", args=[self.product.pk]),
            {"quantity": "abc"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()["success"])

        ok_resp = self.client.post(
            reverse("cart:add", args=[self.product.pk]),
            {"quantity": "1"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertEqual(ok_resp.json()["cart_count"], 1)

    def test_double_cancel_restores_stock_once(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PENDING,
            shipping_full_name="Alice",
            shipping_phone="0600000000",
            shipping_street="10 Rue de Rivoli",
            shipping_city="Paris",
            shipping_postal_code="75001",
            subtotal=Decimal("300.00"),
            total_amount=Decimal("300.00"),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=Decimal("150.00"),
            quantity=2,
            line_total=Decimal("300.00"),
        )
        ok1, _ = cancel_order(order)
        ok2, _ = cancel_order(order)
        self.assertTrue(ok1)
        self.assertFalse(ok2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 7)  # 5 + 2 une seule fois

    def test_dashboard_prevents_reactivating_cancelled_order_and_excludes_from_customer_totals(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_CANCELLED,
            shipping_full_name="Alice",
            shipping_phone="0600000000",
            shipping_street="10 Rue de Rivoli",
            shipping_city="Paris",
            shipping_postal_code="75001",
            subtotal=Decimal("150.00"),
            total_amount=Decimal("150.00"),
        )
        self.client.force_login(self.admin)
        self.client.post(
            reverse("dashboard:order_status", args=[order.order_number]),
            {"status": Order.STATUS_CONFIRMED},
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCELLED)

        cust_resp = self.client.get(reverse("dashboard:customers"))
        self.assertEqual(cust_resp.status_code, 200)
        alice = next(c for c in cust_resp.context["customers"] if c.pk == self.user.pk)
        self.assertEqual(alice.order_count, 0)
        self.assertIsNone(alice.total_spent)

    @override_settings(STRIPE_SECRET_KEY="sk_test_fake_key_for_unit_tests")
    def test_stripe_success_verifies_order_metadata_and_blocks_cancelled(self):
        cancelled = Order.objects.create(
            user=self.user,
            status=Order.STATUS_CANCELLED,
            payment_method=Order.PAYMENT_STRIPE,
            shipping_full_name="Alice",
            shipping_phone="0600000000",
            shipping_street="10 Rue de Rivoli",
            shipping_city="Paris",
            shipping_postal_code="75001",
            subtotal=Decimal("150.00"),
            total_amount=Decimal("150.00"),
        )
        self.client.force_login(self.user)
        resp_cancelled = self.client.get(reverse("payments:create_stripe_checkout", args=[cancelled.order_number]))
        self.assertRedirects(resp_cancelled, reverse("orders:detail", args=[cancelled.order_number]))

        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PENDING,
            payment_method=Order.PAYMENT_STRIPE,
            shipping_full_name="Alice",
            shipping_phone="0600000000",
            shipping_street="10 Rue de Rivoli",
            shipping_city="Paris",
            shipping_postal_code="75001",
            subtotal=Decimal("150.00"),
            total_amount=Decimal("150.00"),
        )
        fake_stripe = MagicMock()
        fake_stripe.checkout.Session.retrieve.return_value = {
            "payment_status": "paid",
            "payment_intent": "pi_test_123",
            "metadata": {"order_number": "SE-AUTRE-COMMANDE"},
        }
        with patch.dict("sys.modules", {"stripe": fake_stripe}):
            resp_bad = self.client.get(
                reverse("payments:stripe_success", args=[order.order_number]),
                {"session_id": "cs_test_wrong"},
            )
        self.assertRedirects(resp_bad, reverse("orders:detail", args=[order.order_number]))
        order.refresh_from_db()
        self.assertFalse(order.is_paid)

        fake_stripe.checkout.Session.retrieve.return_value = {
            "payment_status": "paid",
            "payment_intent": "pi_test_123",
            "metadata": {"order_number": order.order_number},
        }
        with patch.dict("sys.modules", {"stripe": fake_stripe}):
            resp_ok = self.client.get(
                reverse("payments:stripe_success", args=[order.order_number]),
                {"session_id": "cs_test_valid"},
            )
        self.assertRedirects(resp_ok, reverse("orders:confirmation", args=[order.order_number]))
        order.refresh_from_db()
        self.assertTrue(order.is_paid)
        self.assertEqual(order.status, Order.STATUS_CONFIRMED)
        self.assertTrue(Payment.objects.filter(order=order, status=Payment.STATUS_SUCCEEDED).exists())

    def test_dashboard_product_form_rejects_zero_or_invalid_promo(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("dashboard:product_create"),
            {
                "name": "Produit Test Zero",
                "sku": "ZERO-001",
                "category": self.category.pk,
                "brand": self.brand.pk,
                "description": "Desc",
                "price": "0.00",
                "promo_price": "0.00",
                "stock": "5",
                "is_active": "on",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Product.objects.filter(sku="ZERO-001").exists())

    def test_static_css_and_js_have_no_conflict_markers(self):
        from pathlib import Path
        base_dir = Path(__file__).resolve().parent.parent
        for rel in ["static/css/style.css", "static/js/main.js", "templates/base.html", "templates/includes/product_card.html", "templates/core/home.html"]:
            text = (base_dir / rel).read_text(encoding="utf-8")
            self.assertNotIn("<<<<<<<", text, msg=f"Conflit restant dans {rel}")
            self.assertNotIn(">>>>>>>", text, msg=f"Conflit restant dans {rel}")

    def test_health_check_endpoint(self):
        resp = self.client.get(reverse("health"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok", "service": "ShopEasy"})

    def test_catalog_price_filter_accepts_french_comma_and_ignores_negative(self):
        resp_comma = self.client.get(reverse("products:catalog"), {"min_price": "149,50", "max_price": "150,50"})
        self.assertEqual(resp_comma.status_code, 200)
        self.assertContains(resp_comma, "Casque Pro")

        resp_neg = self.client.get(reverse("products:catalog"), {"min_price": "-10"})
        self.assertEqual(resp_neg.status_code, 200)
        self.assertContains(resp_neg, "Casque Pro")

    def test_checkout_data_attributes_use_dot_decimals(self):
        self.client.force_login(self.user)
        # Prix unitaire = 150.00 -> livraison standard gratuite (0.00), express = 14.90
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 1})
        resp = self.client.get(reverse("orders:checkout"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'data-subtotal="150.00"')
        self.assertContains(resp, 'data-standard="0.00"')
        self.assertContains(resp, 'data-express="14.90"')

    def test_cart_update_removes_deactivated_product_and_remove_works(self):
        self.client.force_login(self.user)
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 1})
        item = CartItem.objects.get(cart__user=self.user, product=self.product)

        # Désactivation du produit -> mise à jour refuse et retire l'article
        self.product.is_active = False
        self.product.save(update_fields=["is_active"])
        self.client.post(reverse("cart:update", args=[item.pk]), {"quantity": 2})
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

        # Réactivation -> ajout puis suppression explicite
        self.product.is_active = True
        self.product.save(update_fields=["is_active"])
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"quantity": 1})
        item2 = CartItem.objects.get(cart__user=self.user, product=self.product)
        self.client.post(reverse("cart:remove", args=[item2.pk]))
        self.assertFalse(CartItem.objects.filter(pk=item2.pk).exists())

    def test_order_detail_handles_deactivated_product_without_broken_link(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_DELIVERED,
            shipping_full_name="Alice Dupont",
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
        self.product.is_active = False
        self.product.save(update_fields=["is_active"])

        self.client.force_login(self.user)
        resp = self.client.get(reverse("orders:detail", args=[order.order_number]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Indisponible")
        self.assertNotContains(resp, self.product.get_absolute_url())

    def test_logout_requires_post_and_clears_session(self):
        self.client.force_login(self.user)
        resp_get = self.client.get(reverse("accounts:logout"))
        self.assertEqual(resp_get.status_code, 405)
        resp_post = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(resp_post, reverse("core:home"))
        # Utilisateur déconnecté -> accès au profil redirige vers login
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 302)

    def test_address_crud_and_default_reassignment(self):
        self.client.force_login(self.user)
        resp_add = self.client.post(
            reverse("accounts:address_create"),
            {
                "label": "Bureau",
                "full_name": "Alice Dupont",
                "phone": "0611111111",
                "street_address": "5 Avenue Jean Jaurès",
                "apartment": "",
                "city": "Lyon",
                "postal_code": "69007",
                "country": "France",
                "is_default": "",
            },
        )
        self.assertRedirects(resp_add, reverse("accounts:address_list"))
        bureau = Address.objects.get(user=self.user, label="Bureau")

        # Suppression de l'adresse par défaut -> l'autre devient par défaut
        self.client.post(reverse("accounts:address_delete", args=[self.address.pk]))
        bureau.refresh_from_db()
        self.assertTrue(bureau.is_default)

    def test_stripe_webhook_rejects_unconfigured_and_invalid_signature(self):
        with override_settings(STRIPE_WEBHOOK_SECRET=""):
            resp = self.client.post(reverse("payments:stripe_webhook"), data="{}", content_type="application/json")
            self.assertEqual(resp.status_code, 400)

        with override_settings(STRIPE_WEBHOOK_SECRET="whsec_test_invalid"):
            resp_bad = self.client.post(
                reverse("payments:stripe_webhook"),
                data="{}",
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE="t=1,v1=invalid",
            )
            self.assertEqual(resp_bad.status_code, 400)

    def test_dashboard_stock_update_and_review_moderation(self):
        review = Review.objects.create(
            product=self.product, user=self.user, rating=5, title="Excellent", comment="Très bien"
        )
        self.client.force_login(self.admin)

        self.client.post(reverse("dashboard:stock_update", args=[self.product.pk]), {"stock": "12"})
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 12)

        self.client.post(reverse("dashboard:review_toggle", args=[review.pk]))
        review.refresh_from_db()
        self.assertFalse(review.is_approved)

        self.client.post(reverse("dashboard:review_delete", args=[review.pk]))
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_custom_404_page_renders(self):
        with override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"], SECURE_SSL_REDIRECT=False):
            resp = self.client.get("/page-inexistante-shopeasy/")
            self.assertEqual(resp.status_code, 404)
            self.assertContains(resp, "Page introuvable", status_code=404)

    def test_password_reset_request_flow(self):
        resp = self.client.post(reverse("accounts:password_reset"), {"email": "client@test.com"})
        self.assertRedirects(resp, reverse("accounts:password_reset_done"))
