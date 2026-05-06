from django.urls import path
from .views import DepartmentListView, ProductVariantView, RevisionListView, ChangeRequestListView, ProductView

urlpatterns=[
    path("department_list/", DepartmentListView.as_view(), name="department_list"),
    path("revision_list/", RevisionListView.as_view(), name="revision_list"),
    path("change_request_list/", ChangeRequestListView.as_view(), name="change_request_list"),
    path("product/<int:product_id>", ProductView.as_view(), name="product"),
    path('product_variant_selections/<str:product_variant_id>', ProductVariantView.as_view(), name='product_variant_selections'),
]