"""
Commande Django : python manage.py seed_data
Génère automatiquement un jeu complet de données de démonstration réalistes :
- 1 compte administrateur + 2 comptes clients
- 6 catégories & 6 marques
- 16 produits avec images principales et galeries générées via Pillow
- Adresses de livraison, commandes (dont livrées) et avis clients
"""
import io
from decimal import Decimal
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw
from accounts.models import Address, User
from orders.models import Order, OrderItem
from products.models import Brand, Category, Product, ProductImage
from reviews.models import Review


def generate_product_image(title: str, subtitle: str, bg_rgb: tuple, accent_rgb: tuple, variant: str = "main") -> ContentFile:
    """Crée une image produit moderne et propre avec Pillow."""
    w, h = 800, 800
    img = Image.new("RGB", (w, h), bg_rgb)
    draw = ImageDraw.Draw(img)

    # Formes géométriques modernes
    draw.ellipse([110, 110, 690, 690], fill=accent_rgb)
    draw.rounded_rectangle([180, 180, 620, 620], radius=48, fill=(255, 255, 255))
    draw.rounded_rectangle([220, 230, 580, 520], radius=28, fill=bg_rgb)

    # Bandeau marque / nom
    draw.rounded_rectangle([120, 640, 680, 740], radius=20, fill=(15, 23, 42))
    draw.text((155, 668), title[:34], fill=(255, 255, 255))
    draw.text((155, 702), f"{subtitle}  •  ShopEasy", fill=(250, 204, 21))

    if variant != "main":
        draw.rounded_rectangle([540, 45, 755, 98], radius=16, fill=(37, 99, 235))
        draw.text((575, 64), f"VUE {variant.upper()}", fill=(255, 255, 255))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Génère les données de démonstration complètes pour ShopEasy."

    def handle(self, *args, **options):
        self.stdout.write("Génération des données de démonstration ShopEasy...")

        # 1. Utilisateurs
        admin_user, created = User.objects.get_or_create(
            email="admin@shopeasy.com",
            defaults={
                "first_name": "Admin",
                "last_name": "ShopEasy",
                "username": "admin",
                "is_staff": True,
                "is_superuser": True,
                "phone": "+33 1 40 00 00 00",
            },
        )
        if created:
            admin_user.set_password("Admin1234!")
            admin_user.save()

        client_user, created = User.objects.get_or_create(
            email="client@shopeasy.com",
            defaults={
                "first_name": "Camille",
                "last_name": "Laurent",
                "username": "camille",
                "phone": "+33 6 12 34 56 78",
            },
        )
        if created:
            client_user.set_password("Client1234!")
            client_user.save()

        client2, created = User.objects.get_or_create(
            email="lucas.martin@shopeasy.com",
            defaults={
                "first_name": "Lucas",
                "last_name": "Martin",
                "username": "lucas",
                "phone": "+33 6 98 76 54 32",
            },
        )
        if created:
            client2.set_password("Client1234!")
            client2.save()

        # Adresse par défaut pour le client démo
        Address.objects.get_or_create(
            user=client_user,
            label="Domicile",
            defaults={
                "full_name": "Camille Laurent",
                "phone": "+33 6 12 34 56 78",
                "street_address": "24 Avenue des Champs-Élysées",
                "city": "Paris",
                "postal_code": "75008",
                "country": "France",
                "is_default": True,
            },
        )

        # 2. Catégories
        categories_data = [
            ("Électronique", "Smartphones, audio, tablettes et objets connectés.", "fa-solid fa-microchip"),
            ("Informatique", "Ordinateurs portables, écrans et accessoires pro.", "fa-solid fa-laptop"),
            ("Mode & Lifestyle", "Vêtements contemporains et essentiels urbains.", "fa-solid fa-shirt"),
            ("Chaussures & Sport", "Sneakers, running et équipements d'entraînement.", "fa-solid fa-person-running"),
            ("Maison & Design", "Objets connectés, luminaires et décoration.", "fa-solid fa-couch"),
            ("Accessoires", "Sacs, montres et maroquinerie moderne.", "fa-solid fa-bag-shopping"),
        ]
        categories = {}
        for name, desc, icon in categories_data:
            cat, _ = Category.objects.get_or_create(name=name, defaults={"description": desc, "icon": icon})
            categories[name] = cat

        # 3. Marques
        brands_data = [
            ("AeroTech", "Innovation technologique et audio haute fidélité."),
            ("NordicWear", "Prêt-à-porter minimaliste aux coupes impeccables."),
            ("Stryde", "Performance sportive et sneakers nouvelle génération."),
            ("LuminaHome", "Design intérieur intelligent et durable."),
            ("Kinetix", "Postes de travail et informatique haute performance."),
            ("Velora", "Accessoires urbains et maroquinerie fonctionnelle."),
        ]
        brands = {}
        for name, desc in brands_data:
            b, _ = Brand.objects.get_or_create(name=name, defaults={"description": desc})
            brands[name] = b

        # 4. 16 Produits réalistes
        products_data = [
            ("Casque Audio Sans Fil AeroPulse Pro", "SE-AUD-001", "Électronique", "AeroTech", "249.00", "199.00", 24, True, 85, (226, 232, 240), (37, 99, 235)),
            ("Montre Connectée AeroWatch S4", "SE-WTC-002", "Électronique", "AeroTech", "329.00", "279.00", 18, True, 64, (219, 234, 254), (15, 23, 42)),
            ("Écouteurs Intra-Auriculaires AirBeat", "SE-EAR-003", "Électronique", "AeroTech", "149.00", None, 40, False, 112, (241, 245, 249), (59, 130, 246)),
            ("Ultrabook Kinetix Air 14 Pouces", "SE-LAP-004", "Informatique", "Kinetix", "1199.00", "1049.00", 9, True, 42, (224, 231, 255), (30, 64, 175)),
            ("Clavier Mécanique Sans Fil K-Type", "SE-KEY-005", "Informatique", "Kinetix", "139.00", None, 31, False, 73, (241, 245, 249), (15, 23, 42)),
            ("Écran 4K UltraSharp 27 Pouces", "SE-MON-006", "Informatique", "Kinetix", "449.00", "389.00", 4, True, 37, (219, 234, 254), (37, 99, 235)),
            ("Veste Technique Urbaine StormShell", "SE-JKT-007", "Mode & Lifestyle", "NordicWear", "189.00", "149.00", 15, True, 56, (226, 232, 240), (30, 41, 59)),
            ("Sweat à Capuche Coton Bio Essential", "SE-HOD-008", "Mode & Lifestyle", "NordicWear", "79.00", None, 45, False, 98, (248, 250, 252), (51, 65, 85)),
            ("Manteau Laine Minimaliste Oslo", "SE-COT-009", "Mode & Lifestyle", "NordicWear", "259.00", None, 3, False, 29, (226, 232, 240), (15, 23, 42)),
            ("Sneakers Running Stryde Velocity X", "SE-SHU-010", "Chaussures & Sport", "Stryde", "159.00", "129.00", 27, True, 134, (254, 249, 195), (37, 99, 235)),
            ("Baskets Lifestyle Stryde Court 90", "SE-SHU-011", "Chaussures & Sport", "Stryde", "119.00", None, 36, False, 88, (241, 245, 249), (234, 179, 8)),
            ("Sac de Sport Compact Performance", "SE-BAG-012", "Chaussures & Sport", "Stryde", "65.00", "54.00", 22, False, 49, (224, 242, 254), (37, 99, 235)),
            ("Lampe de Bureau LED Lumina Arc", "SE-LMP-013", "Maison & Design", "LuminaHome", "89.00", None, 19, True, 61, (254, 243, 199), (15, 23, 42)),
            ("Enceinte Salon Design Lumina Sound", "SE-SPK-014", "Maison & Design", "LuminaHome", "199.00", "169.00", 12, False, 47, (226, 232, 240), (37, 99, 235)),
            ("Sac à Dos Ordinateur Velora Nomad 16", "SE-BPK-015", "Accessoires", "Velora", "109.00", "89.00", 20, True, 77, (219, 234, 254), (15, 23, 42)),
            ("Portefeuille Cuir Slim RFID Velora", "SE-WLT-016", "Accessoires", "Velora", "59.00", None, 2, False, 52, (241, 245, 249), (30, 64, 175)),
        ]

        created_products = []
        for name, sku, cat_name, brand_name, price, promo, stock, featured, sales, bg, accent in products_data:
            product, is_new = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "category": categories[cat_name],
                    "brand": brands[brand_name],
                    "short_description": f"{name} signé {brand_name} — finitions haut de gamme et garantie 2 ans.",
                    "description": (
                        f"Découvrez {name} de la marque {brand_name}. Conçu pour allier design contemporain, "
                        f"durabilité et confort au quotidien, ce produit de la catégorie {cat_name} répond aux "
                        f"exigences les plus élevées.\n\n"
                        "Points forts :\n"
                        "• Matériaux sélectionnés et finitions soignées\n"
                        "• Expédition rapide sous 24-48h depuis nos entrepôts\n"
                        f"• Retours gratuits sous 30 jours et garantie constructeur 2 ans"
                    ),
                    "price": Decimal(price),
                    "promo_price": Decimal(promo) if promo else None,
                    "stock": stock,
                    "is_featured": featured,
                    "sales_count": sales,
                },
            )
            if not product.main_image:
                img_file = generate_product_image(name, brand_name, bg, accent, "main")
                product.main_image.save(f"{sku.lower()}_main.png", img_file, save=True)
            if not product.gallery.exists():
                for idx, label in enumerate(["detail", "angle"], start=1):
                    g_img = generate_product_image(name, cat_name, accent, bg, label)
                    pi = ProductImage(product=product, alt_text=f"{name} - vue {label}", order=idx)
                    pi.image.save(f"{sku.lower()}_{label}.png", g_img, save=True)
            created_products.append(product)

        # 5. Commande livrée de démonstration pour client@shopeasy.com (permet les avis vérifiés)
        if not Order.objects.filter(user=client_user).exists() and len(created_products) >= 3:
            p1, p2, p3 = created_products[0], created_products[9], created_products[14]
            subtotal = p1.effective_price + p2.effective_price
            order = Order.objects.create(
                user=client_user,
                status=Order.STATUS_DELIVERED,
                shipping_method=Order.SHIPPING_STANDARD,
                payment_method=Order.PAYMENT_STRIPE,
                is_paid=True,
                paid_at=timezone.now(),
                shipping_full_name="Camille Laurent",
                shipping_phone="+33 6 12 34 56 78",
                shipping_street="24 Avenue des Champs-Élysées",
                shipping_city="Paris",
                shipping_postal_code="75008",
                shipping_country="France",
                subtotal=subtotal,
                shipping_cost=Decimal("0.00"),
                total_amount=subtotal,
            )
            OrderItem.objects.create(order=order, product=p1, product_name=p1.name, unit_price=p1.effective_price, quantity=1, line_total=p1.effective_price)
            OrderItem.objects.create(order=order, product=p2, product_name=p2.name, unit_price=p2.effective_price, quantity=1, line_total=p2.effective_price)

            # Avis clients vérifiés
            Review.objects.get_or_create(
                user=client_user,
                product=p1,
                defaults={
                    "rating": 5,
                    "title": "Qualité sonore exceptionnelle !",
                    "comment": "Réduction de bruit bluffante, autonomie incroyable et livraison très rapide.",
                },
            )
            Review.objects.get_or_create(
                user=client2,
                product=p2,
                defaults={
                    "rating": 5,
                    "title": "Ultra légères et confortables",
                    "comment": "Parfaites pour le running comme pour la ville. Le rapport qualité-prix est top.",
                },
            )
            Review.objects.get_or_create(
                user=client2,
                product=p3,
                defaults={
                    "rating": 4,
                    "title": "Très pratique au quotidien",
                    "comment": "Compartiment ordinateur bien protégé et design super élégant.",
                },
            )

        self.stdout.write(self.style.SUCCESS(f"Données générées avec succès ({len(created_products)} produits) !"))
        self.stdout.write("  Admin  : admin@shopeasy.com  / Admin1234!")
        self.stdout.write("  Client : client@shopeasy.com / Client1234!")
