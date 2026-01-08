from django.urls import path
from .views import BatchCreateView, ProductVariantView


urlpatterns=[
    path("batch/create/", BatchCreateView.as_view(), name="create"),
    path("product_variant/<str:product_variant_id>", ProductVariantView.as_view(), name="product_variant_info"),
]