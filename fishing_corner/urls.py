from django.urls import path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from catalog import views

urlpatterns = [
    path("", RedirectView.as_view(url="/api/docs/", permanent=False)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/auth/login/", views.LoginView.as_view()),
    path("api/auth/logout/", views.LogoutView.as_view()),
    path("api/auth/me/", views.MeView.as_view()),
    path("api/categories/", views.CategoryView.as_view()),
    path("api/brands/", views.BrandView.as_view()),
    path("api/products/", views.ProductsView.as_view()),
    path("api/products/<slug:product_id>/", views.ProductDetailView.as_view()),
]
