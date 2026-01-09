from django.urls import path
from .views import BatchCreateView


urlpatterns=[
    path("batch/create/", BatchCreateView.as_view(), name="create"),
]