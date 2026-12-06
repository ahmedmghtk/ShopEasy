from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    path("valider/", views.checkout_view, name="checkout"),
    path("mes-commandes/", views.order_list_view, name="list"),
    path("confirmation/<str:order_number>/", views.order_confirmation_view, name="confirmation"),
    path("<str:order_number>/", views.order_detail_view, name="detail"),
    path("<str:order_number>/annuler/", views.order_cancel_view, name="cancel"),
]
