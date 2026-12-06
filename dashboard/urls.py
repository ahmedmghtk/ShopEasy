from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("produits/", views.product_list_view, name="products"),
    path("produits/ajouter/", views.product_create_view, name="product_create"),
    path("produits/<int:pk>/modifier/", views.product_edit_view, name="product_edit"),
    path("produits/<int:pk>/supprimer/", views.product_delete_view, name="product_delete"),
    path("stocks/", views.stock_management_view, name="stocks"),
    path("stocks/<int:pk>/modifier/", views.stock_update_view, name="stock_update"),
    path("categories-marques/", views.categories_brands_view, name="categories_brands"),
    path("categories/<int:pk>/supprimer/", views.category_delete_view, name="category_delete"),
    path("marques/<int:pk>/supprimer/", views.brand_delete_view, name="brand_delete"),
    path("commandes/", views.order_list_view, name="orders"),
    path("commandes/<str:order_number>/statut/", views.order_status_update_view, name="order_status"),
    path("clients/", views.customer_list_view, name="customers"),
    path("avis/", views.review_list_view, name="reviews"),
    path("avis/<int:pk>/basculer/", views.review_toggle_view, name="review_toggle"),
    path("avis/<int:pk>/supprimer/", views.review_delete_view, name="review_delete"),
]
