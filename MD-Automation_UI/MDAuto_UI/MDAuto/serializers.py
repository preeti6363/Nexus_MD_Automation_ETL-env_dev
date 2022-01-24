from django.contrib.auth.models import User,Group
from rest_framework import serializers
from .models import Sysuser, users, MDAutoPost

# class productSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = product_selection
#         fields = ('site_code', 'fp_gcas')

# class UserSerializer(serializers.HyperlinkedModelSerializer):
#     class Meta:
#         model = User
#         fields = ['url', 'username', 'email', 'groups']


class GroupSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Group
        fields = ['url', 'name']

class UserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name')

class SysuserSerializer(serializers.ModelSerializer):

    class Meta:
        model = Sysuser
        fields = ('sysuserid', 'logonname', 'sysuserdesc')


class MDAutoPostSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(many=False)

    class Meta:
        model = MDAutoPost
        fields = ('id', 'user', 'date', 'body')
