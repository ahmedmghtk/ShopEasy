from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve


def health_check_view(request):
    return JsonResponse({"status": "ok", "service": "ShopEasy"})


urlpatterns = [
    path("health/", health_check_view, name="health"),
    path("django-admin/", admin.site.urls),
    path("", include("core.urls")),
    path("compte/", include("accounts.urls")),
    path("catalogue/", include("products.urls")),
    path("panier/", include("cart.urls")),
    path("commandes/", include("orders.urls")),
    path("paiements/", include("payments.urls")),
    path("avis/", include("reviews.urls")),
    path("admin-panel/", include("dashboard.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif getattr(settings, "SERVE_MEDIA", False):
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
