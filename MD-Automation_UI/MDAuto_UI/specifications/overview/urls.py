from django.urls import path

from .views import (
    SpecificationDetailsView,
    SpecificationEditOptionsView,
    SpecificationView,
)


urlpatterns = [
    path('', SpecificationView.as_view(), name='specification'),
    path(
        'edit-options/',
        SpecificationEditOptionsView.as_view(),
        name='specification-edit-options',
    ),
    path(
        '<str:spec_id>/<str:spec_version>/',
        SpecificationDetailsView.as_view(),
        name='specification-details',
    ),
]
