from django.conf.urls import url
from django.urls import path, include
from .views import (productapi, transformapi, homepage, testmethodapi, matchingapi, modelassignapi,
                    reviewapi, cmtCheckerApi, loginapi, retaintemplate, dataloadapi, getsamlresponseapi, masterframeapi,
                    mastermatchingapi, masterReviewapi,
                    savedataapi)
from django.contrib.auth.views import LoginView, LogoutView, UserModel
from django.views.generic import TemplateView
from django.contrib.auth.models import User, Group
from rest_framework_jwt.views import obtain_jwt_token, refresh_jwt_token
from rest_framework import routers
from . import views

router = routers.DefaultRouter(trailing_slash=False)
router.register(r'posts', views.MDAutoPostViewSet)
router.register(r'users', views.UserViewSet)

urlpatterns = [
    # DESCRIPTION: to map respective web page in UI
    # INPUTS:
    #     add url to map the views.py function to display on UI
    # OUTPUTS:
    #     to display url mapped to respective functions in views.py
    # NOTES: two caveats while during df transformation
    # REVISION HISTORY
    # Name            Date         Reason    Github Commit
    # Siraz           Dec-2020        created   None
    # ---------------------------------------------------------------------------

    path('productapi/', productapi, name="productapi"),
    path('masterframeapi/', masterframeapi, name='masterframeapi'),
    path('masterReviewapi/', masterReviewapi, name='masterReviewapi'),
    path('mastermatchingapi/', mastermatchingapi, name='mastermatchingapi'),
    path('transformapi/', transformapi, name="transformapi"),
    path('testmethodapi/', testmethodapi, name="testmethodapi"),
    path('matchingapi/', matchingapi, name="matchingapi"),
    path('modelassignapi/', modelassignapi, name="modelassignapi"),
    path('reviewapi/', reviewapi, name="reviewapi"),
    path('cmtcheckerapi/', cmtCheckerApi, name="cmtCheckerApi"),
    path('loginapi/', loginapi, name="loginapi"),
    path('homepage/', homepage, name="homepage"),
    path('retaintemplate/', retaintemplate, name="retaintemplate"),
    path('dataloadapi/', dataloadapi, name="dataloadapi"),
    path('savedataapi/', savedataapi, name="savedataapi"),
    path('getsamlresponseapi/', getsamlresponseapi, name="getsamlresponseapi"),
    path(r'api/', include(router.urls)),
    path(r'', views.index, name='index'),
]
