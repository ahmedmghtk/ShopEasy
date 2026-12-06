from decimal import Decimal
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from django.utils.text import slugify
from accounts.validators import validate_image_file


class Category(models.Model):
    name = models.CharField("Nom", max_length=120, unique=True)
    slug = models.SlugField("Slug", max_length=140, unique=True, blank=True)
    description = models.TextField("Description", blank=True)
    icon = models.CharField("Icône Font Awesome", max_length=60, default="fa-solid fa-tag", blank=True)
    image = models.ImageField("Image", upload_to="categories/", blank=True, null=True, validators=[validate_image_file])
    is_active = models.BooleanField("Active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('products:catalog')}?category={self.slug}"


class Brand(models.Model):
    name = models.CharField("Nom", max_length=120, unique=True)
    slug = models.SlugField("Slug", max_length=140, unique=True, blank=True)
    description = models.TextField("Description", blank=True)
    logo = models.ImageField("Logo", upload_to="brands/", blank=True, null=True, validators=[validate_image_file])
    is_active = models.BooleanField("Active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Marque"
        verbose_name_plural = "Marques"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    name = models.CharField("Nom du produit", max_length=200)
    slug = models.SlugField("Slug", max_length=220, unique=True, blank=True)
    sku = models.CharField("Référence (SKU)", max_length=64, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products", verbose_name="Catégorie")
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="products", verbose_name="Marque")
    short_description = models.CharField("Résumé court", max_length=280, blank=True)
    description = models.TextField("Description détaillée")
    price = models.DecimalField("Prix (€)", max_digits=10, decimal_places=2)
    promo_price = models.DecimalField("Prix promotionnel (€)", max_digits=10, decimal_places=2, blank=True, null=True)
    stock = models.PositiveIntegerField("Stock disponible", default=0)
    main_image = models.ImageField(
        "Image principale", upload_to="products/", blank=True, null=True, validators=[validate_image_file]
    )
    is_active = models.BooleanField("Actif", default=True)
    is_featured = models.BooleanField("Mis en avant", default=False)
    sales_count = models.PositiveIntegerField("Nombre de ventes", default=0)
    views_count = models.PositiveIntegerField("Nombre de vues", default=0)
    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    updated_at = models.DateTimeField("Dernière mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["slug"]),
            models.Index(fields=["is_active", "created_at"]),
            models.Index(fields=["price"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("products:detail", kwargs={"slug": self.slug})

    @property
    def effective_price(self) -> Decimal:
        if self.promo_price is not None and Decimal("0") < self.promo_price < self.price:
            return self.promo_price
        return self.price

    @property
    def is_on_sale(self) -> bool:
        return self.promo_price is not None and Decimal("0") < self.promo_price < self.price

    @property
    def discount_percent(self) -> int:
        if not self.is_on_sale or self.price <= 0:
            return 0
        return int(round((1 - (self.promo_price / self.price)) * 100))

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def average_rating(self) -> float:
        agg = self.reviews.filter(is_approved=True).aggregate(avg=Avg("rating"))
        return round(float(agg["avg"] or 0), 1)

    @property
    def review_count(self) -> int:
        return self.reviews.filter(is_approved=True).count()


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="gallery", verbose_name="Produit")
    image = models.ImageField("Image", upload_to="products/gallery/", validators=[validate_image_file])
    alt_text = models.CharField("Texte alternatif", max_length=160, blank=True)
    order = models.PositiveSmallIntegerField("Ordre", default=0)

    class Meta:
        verbose_name = "Image produit"
        verbose_name_plural = "Galerie produit"
        ordering = ["order", "id"]

    def __str__(self):
        return f"Image de {self.product.name} (#{self.pk})"
