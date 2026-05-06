from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import BatchCreateView, BatchFileUploadView, DatasetViewSet


urlpatterns= [
    path("batch/create/", BatchCreateView.as_view(), name="batch_create"),
    path("batch/upload/", BatchFileUploadView.as_view(), name="batch_upload"),
]

router = DefaultRouter()
router.register('batch/history', DatasetViewSet, basename='batch_history')

urlpatterns += router.urls