"""MDAuto_UI URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
#from rest_framework_simplejwt.views import obtain_jwt_token, refresh_jwt_token
#rest_framework_simplejwt.authentication.JWTAuthentication
from .views import welcome

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', welcome,name='welcome'),
    path('mdauto/',include('MDAuto.urls')),
    #path(r'api/token/', TokenObtainPairView),
    #path(r'api-token-auth/', obtain_jwt_token),
    #path(r'api/token/refresh/', TokenRefreshView),
    #path(r'api-token-refresh/', refresh_jwt_token),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/copyfpc/', include('copyfpc.urls')),
    path('api/nexus/', include('nexus.urls')),
    path('api/specifications/', include('specifications.urls')),
    path('api/copymaterial/', include('copymaterial.urls')),
    path('api/', include('batches.urls')),
]
