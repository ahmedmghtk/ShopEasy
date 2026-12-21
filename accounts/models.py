from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from .validators import validate_image_file


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        email = self.normalize_email(email).strip().lower()
        extra_fields.setdefault("username", email.split("@")[0])
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    email = models.EmailField("Adresse e-mail", unique=True)
    username = models.CharField("Nom d'utilisateur", max_length=150, blank=True)
    phone = models.CharField("Téléphone", max_length=30, blank=True)
    avatar = models.ImageField(
        "Photo de profil",
        upload_to="avatars/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    created_at = models.DateTimeField("Date d'inscription", auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ["-date_joined"]

    def __str__(self):
        return self.get_full_name() or self.email

    @property
    def display_name(self):
        return self.get_full_name().strip() or self.email.split("@")[0]


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses", verbose_name="Utilisateur")
    label = models.CharField("Libellé", max_length=60, default="Domicile")
    full_name = models.CharField("Nom complet", max_length=150)
    phone = models.CharField("Téléphone", max_length=30)
    street_address = models.CharField("Adresse (rue, n°)", max_length=255)
    apartment = models.CharField("Complément d'adresse", max_length=100, blank=True)
    city = models.CharField("Ville", max_length=100)
    postal_code = models.CharField("Code postal", max_length=20)
    country = models.CharField("Pays", max_length=100, default="France")
    is_default = models.BooleanField("Adresse par défaut", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Adresse de livraison"
        verbose_name_plural = "Adresses de livraison"
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.label} — {self.street_address}, {self.postal_code} {self.city}"

    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)
