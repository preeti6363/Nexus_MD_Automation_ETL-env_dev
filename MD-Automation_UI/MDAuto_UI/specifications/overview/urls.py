from django.urls import path

from .views import (
    SpecificationDetailsView,
    SpecificationEditOptionsView,
    SpecificationView,
    SpecificationVersionView,
    SecurityDepartmentSearchView,
)


urlpatterns = [
    path('', SpecificationView.as_view(), name='specification'),
    path(
        'security-departments/',
        SecurityDepartmentSearchView.as_view(),
        name='security-department-search',
    ),
    path(
        'edit-options/',
        SpecificationEditOptionsView.as_view(),
        name='specification-edit-options',
    ),
    path(
        '<str:spec_id>/<str:spec_version>/versions/',
        SpecificationVersionView.as_view(),
        name='specification-versions',
    ),
    path(
        '<str:spec_id>/<str:spec_version>/',
        SpecificationDetailsView.as_view(),
        name='specification-details',
    ),
]
