from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import BatchCreateView, DatasetViewSet


urlpatterns= [
    path("batch/create/", BatchCreateView.as_view(), name="batch_create"),
]

router = DefaultRouter()
router.register('batch/history', DatasetViewSet, basename='batch_history')

urlpatterns += router.urls