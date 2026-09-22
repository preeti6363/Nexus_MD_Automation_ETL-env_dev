from django.urls import include, path


urlpatterns = [
    path('', include('specifications.overview.urls')),
]
