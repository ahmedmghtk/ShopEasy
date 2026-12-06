from django.urls import path
from . import views

app_name = "cart"

urlpatterns = [
    path("", views.cart_detail_view, name="detail"),
    path("ajouter/<int:product_id>/", views.cart_add_view, name="add"),
    path("modifier/<int:item_id>/", views.cart_update_view, name="update"),
    path("supprimer/<int:item_id>/", views.cart_remove_view, name="remove"),
]
