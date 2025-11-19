from django.urls import path
from .views import BatchCreateView


urlpatterns=[
    path("create/", BatchCreateView.as_view(), name="create"),
]