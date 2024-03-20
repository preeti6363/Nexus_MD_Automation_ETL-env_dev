from django.urls import path
from .views import DepartmentListView, RevisionListView, ChangeRequestListView

urlpatterns=[
    path("department_list/", DepartmentListView.as_view(), name="department_list"),
    path("revision_list/", RevisionListView.as_view(), name="revision_list"),
    path("change_request_list/", ChangeRequestListView.as_view(), name="change_request_list"),
]