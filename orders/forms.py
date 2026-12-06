from django import forms
from accounts.models import Address
from .models import Order


class CheckoutForm(forms.Form):
    address_id = forms.ChoiceField(
        label="Adresse enregistrée", required=False,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
    )
    use_new_address = forms.BooleanField(
        label="Utiliser une nouvelle adresse", required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input", "id": "id_use_new_address"}),
    )
    shipping_full_name = forms.CharField(
        label="Nom complet", max_length=150, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Prénom Nom"}),
    )
    shipping_phone = forms.CharField(
        label="Téléphone", max_length=30, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+33 6 00 00 00 00"}),
    )
    shipping_street = forms.CharField(
        label="Adresse (rue, n°)", max_length=255, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "12 Rue de la Paix"}),
    )
    shipping_apartment = forms.CharField(
        label="Complément d'adresse", max_length=100, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Optionnel"}),
    )
    shipping_city = forms.CharField(
        label="Ville", max_length=100, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Paris"}),
    )
    shipping_postal_code = forms.CharField(
        label="Code postal", max_length=20, required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "75001"}),
    )
    shipping_country = forms.CharField(
        label="Pays", max_length=100, required=False, initial="France",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    save_address = forms.BooleanField(
        label="Enregistrer cette adresse dans mon profil", required=False, initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    shipping_method = forms.ChoiceField(
        label="Mode de livraison", choices=Order.SHIPPING_CHOICES, initial=Order.SHIPPING_STANDARD,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
    )
    payment_method = forms.ChoiceField(
        label="Mode de paiement", choices=Order.PAYMENT_METHOD_CHOICES, initial=Order.PAYMENT_COD,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
    )
    notes = forms.CharField(
        label="Instructions de livraison (optionnel)", required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
    )
    idempotency_key = forms.CharField(widget=forms.HiddenInput(), required=True)

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        addresses = list(Address.objects.filter(user=user))
        self.fields["address_id"].choices = [(str(a.pk), str(a)) for a in addresses]
        if addresses and not self.is_bound:
            default_addr = next((a for a in addresses if a.is_default), addresses[0])
            self.fields["address_id"].initial = str(default_addr.pk)
        elif not addresses:
            self.fields["use_new_address"].initial = True

    def clean(self):
        cleaned = super().clean()
        use_new = cleaned.get("use_new_address")
        address_id = cleaned.get("address_id")
        if not address_id:
            use_new = True
            cleaned["use_new_address"] = True
        if use_new:
            for field, msg in [
                ("shipping_full_name", "Le nom du destinataire est obligatoire."),
                ("shipping_phone", "Le téléphone est obligatoire."),
                ("shipping_street", "L'adresse est obligatoire."),
                ("shipping_city", "La ville est obligatoire."),
                ("shipping_postal_code", "Le code postal est obligatoire."),
            ]:
                if not cleaned.get(field):
                    self.add_error(field, msg)
        else:
            addr = Address.objects.filter(pk=address_id, user=self.user).first()
            if not addr:
                raise forms.ValidationError("L'adresse sélectionnée est invalide.")
            cleaned["selected_address"] = addr
        return cleaned
