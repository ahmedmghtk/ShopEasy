from django.urls import path
from . import views

app_name = "products"

urlpatterns = [
    path("", views.catalog_view, name="catalog"),
    path("produit/<slug:slug>/", views.product_detail_view, name="detail"),
]
