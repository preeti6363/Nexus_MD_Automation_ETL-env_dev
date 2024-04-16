from django.urls import path
from .views import CopyMaterialItemListView, CopyMaterialItemView, FileUploadView, TriggerCopymaterial


urlpatterns=[
    path("items/", CopyMaterialItemListView.as_view(), name="cm_items"),
    path("items/<int:pk>", CopyMaterialItemView.as_view(), name="cm_item"),
    path("upload/", FileUploadView.as_view(), name="cm_upload"),
    path("trigger/", TriggerCopymaterial.as_view(), name="cm_trigger"),
]