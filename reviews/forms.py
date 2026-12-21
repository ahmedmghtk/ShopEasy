from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label="Votre note",
        coerce=int,
        choices=[(i, f"{i} étoile{'s' if i > 1 else ''}") for i in range(5, 0, -1)],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Review
        fields = ["rating", "title", "comment"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Résumez votre expérience"}),
            "comment": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "Partagez votre avis détaillé sur ce produit..."}
            ),
        }
