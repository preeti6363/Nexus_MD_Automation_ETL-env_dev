# Settings for Development environment

from MDAuto_UI.settings.common import *
import sys
DEBUG = False


ALLOWED_HOSTS = ['*']
#print('In deve',MD_Load_Key.token_auth)
# update local path to import ETL methods to run from UI

etl_path = 'C:\\Cycle6\\Nexus_MD_Automation_ETL\\'
fpm_path =  'C:\\Cycle6\\Nexus_MD_Automation_ETL\\nexus-fpm-Dev-0.0\\App'
cmt_path =  'C:\\Cycle6\\Nexus_MD_Automation_ETL\\NEXUS_CMT_CHECKER\\'
django_path =  'C:\\Cycle6\\Nexus_MD_Automation_ETL\\MD-Automation_UI\\MDAuto_UI\\MDAuto'
sys.path = ['', etl_path, fpm_path, cmt_path, django_path] + sys.path
sys.path = ['', etl_path, fpm_path, cmt_path, django_path] + sys.path

# Database
# https://docs.djangoproject.com/en/3.1/ref/settings/#databases
DATABASES = {
    # 'default': {
    #     'ENGINE': 'django.db.backends.sqlite3',
    #     'NAME': BASE_DIR / 'db.sqlite3',
    # }
    'default': {
        'ENGINE': 'sql_server.pyodbc',
        'NAME': 'azw-nxautowind',
        'USER': 'nxautomd',
        'PASSWORD': 'Hadoop21!Srv?',
        'HOST': 'azw-nxautomwind.np-cloud-pg.com',
        'PORT': '1433',
        'OPTIONS': {
            'driver': 'ODBC Driver 17 for SQL Server',
        }},
    'mdps': {
        'ENGINE': 'django.db.backends.oracle',
        'NAME': 'GRDLQ301',
        'USER': 'EA4643[LV_SENSORY_PROD]',
        'PASSWORD': 'Y_musawwir7',
        'HOST': 'azl-adlg3614d.np-cloud-pg.com',
        'PORT': '1524',
        # 'OPTIONS': {
        #     'lib_dir': "C:\\Users\\gm.s\\Documents\\GitHub\\nexus_cmt_checker\\instantclient_19_11"
        # }
        }
    # 'default': {
    #     'ENGINE': 'django.db.backends.mysql',
    #     'NAME': 'vidops_inventory',
    #     'USER': 'autouser',
    #     'PASSWORD': 'auto1234',
    #     'HOST': '127.0.0.1',
    #     'PORT': '3306'
    #     }
}
