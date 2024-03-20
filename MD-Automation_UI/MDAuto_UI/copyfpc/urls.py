from django.urls import path
from .views import CopyfpcItemListView, CopyfpcItemView, FileUploadView, TriggerCopyfpc


urlpatterns=[
    path("items/", CopyfpcItemListView.as_view(), name="items"),
    path("items/<int:pk>", CopyfpcItemView.as_view(), name="item"),
    path("upload/", FileUploadView.as_view(), name="upload"),
    path("trigger/", TriggerCopyfpc.as_view(), name="trigger"),
]