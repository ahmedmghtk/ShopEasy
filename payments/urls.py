from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("stripe/checkout/<str:order_number>/", views.create_stripe_checkout_view, name="create_stripe_checkout"),
    path("stripe/succes/<str:order_number>/", views.stripe_success_view, name="stripe_success"),
    path("stripe/annule/<str:order_number>/", views.stripe_cancel_view, name="stripe_cancel"),
    path("stripe/webhook/", views.stripe_webhook_view, name="stripe_webhook"),
]
