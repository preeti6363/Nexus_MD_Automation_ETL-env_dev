# Settings for Development environment

from MDAuto_UI.settings.common import *
from MDAuto_UI.settings.config import build_oracle_database_config

import sys
import os
from dotenv import dotenv_values
DEBUG = False
ALLOWED_HOSTS = ['*']
# print('In deve',MD_Load_Key.token_auth)

etl_path = os.path.abspath('..\\..\\ /').rstrip(" ")
fpm_path = os.path.abspath("{}nexus-fpm-Dev-0.0\\App".format(etl_path))
django_path = os.path.abspath("{}MD-Automation_UI\\MDAuto_UI\\MDAuto".format(etl_path))

sys.path = ['', etl_path, fpm_path, django_path] + sys.path
# etl_path = os.path.abspath('..\\..\\ /').rstrip(" ")
# fpm_path = os.path.abspath("{}nexus-fpm-Dev-0.0\\App".format(etl_path))
# django_path = os.path.abspath("{}MD-Automation_UI\\MDAuto_UI\\MDAuto".format(etl_path))
# sys.path = ['', etl_path, fpm_path, django_path] + sys.path

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'http')
SECURE_SSL_REDIRECT=False
ACCOUNT_DEFAULT_HTTP_PROTOCOL = "http"
CORS_ALLOW_ALL_ORIGINS = True

# DB CREDENTIALS
default = CONFIG.mssql_secret
ora = CONFIG.nexus_secret
env_config = dotenv_values(".env")

# https://docs.djangoproject.com/en/3.1/ref/settings/#databases
DATABASES = {
    'default': {
        'ENGINE': 'mssql',
        'NAME': default['database'],
        'USER': default['user_azw'],
        'PASSWORD': default['password_azw'],
        'HOST': CONFIG.extract_hostname(default['redirect_url']),
        'PORT': '1433',
        'CONN_MAX_AGE': 300,
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': {
            'driver': env_config.get('SQL_SERVER_ODBC_DRIVER', 'ODBC Driver 17 for SQL Server'),
        }},
    'mdps': {
        'ENGINE': 'django.db.backends.oracle',
        **build_oracle_database_config(ora),
        'USER': ora['user'],
        'PASSWORD': ora['password'],
        # 'OPTIONS': {
        #     'lib_dir': "C:\\Users\\gm.s\\Documents\\GitHub\\nexus_cmt_checker\\instantclient_19_11"
        # }
    }
}
