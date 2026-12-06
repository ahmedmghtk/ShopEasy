from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from .models import Address, User


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(
        label="Prénom", max_length=100, required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Votre prénom"}),
    )
    last_name = forms.CharField(
        label="Nom", max_length=100, required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Votre nom"}),
    )
    email = forms.EmailField(
        label="Adresse e-mail", required=True,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "vous@exemple.com"}),
    )
    phone = forms.CharField(
        label="Téléphone (optionnel)", max_length=30, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+33 6 00 00 00 00"}),
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update({"class": "form-control", "placeholder": "8 caractères minimum"})
        self.fields["password2"].widget.attrs.update({"class": "form-control", "placeholder": "Confirmez le mot de passe"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse e-mail.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].strip().lower()
        user.username = user.email.split("@")[0]
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="Adresse e-mail",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "vous@exemple.com"}),
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "••••••••"}),
    )
    remember_me = forms.BooleanField(
        label="Rester connecté", required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")
        if email and password:
            self.user_cache = authenticate(self.request, username=email.strip().lower(), password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Adresse e-mail ou mot de passe incorrect.")
            if not self.user_cache.is_active:
                raise forms.ValidationError("Ce compte est désactivé.")
        return cleaned

    def get_user(self):
        return self.user_cache


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "avatar"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "avatar": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = [
            "label", "full_name", "phone", "street_address",
            "apartment", "city", "postal_code", "country", "is_default",
        ]
        widgets = {
            "label": forms.TextInput(attrs={"class": "form-control", "placeholder": "Domicile, Bureau..."}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "street_address": forms.TextInput(attrs={"class": "form-control"}),
            "apartment": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optionnel"}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "postal_code": forms.TextInput(attrs={"class": "form-control"}),
            "country": forms.TextInput(attrs={"class": "form-control"}),
            "is_default": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
