import json
import sys
import tempfile
import os
import threading
from dotenv import dotenv_values

# Azure Libraries
from azure.keyvault.secrets import SecretClient
from azure.identity import ClientSecretCredential
from azure.storage.blob import BlobServiceClient

# Graph API Libraries.  e.g. for SharePoint
import msal
from msal.authority import (AuthorityBuilder, AZURE_PUBLIC)

INCLUDE_ENOVIA = True  # Needed only for Use Case 2
RUN_LOCAL = False


def get_credential(name):
    config = dotenv_values(".env")
    credential = config.get(name)
    if not credential:
        credential = os.environ.get(name)
    return credential


# environment = os.environ.get('NEXUS_ENV', 'nx-d.pg.com')  # 'nx-d.pg.com'
environment = get_credential('ENVIRONMENT')

class MdmaConfig():
    config_map = {
        'nx-d.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-DEV',
            'nexus': 'NEXUS-D',
            'storage': 'storage-dev',
            'nexus_cert': 'nexus-dev.pem',
            'fpm_url': 'https://azw-nx-fdmdev01.int.pg.com/api/',
        },
        'nx-t.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-DEV',
            'nexus': 'NEXUS-TST',
            'storage': 'storage-dev',
            'nexus_cert': 'nexus-qa.pem',
            'fpm_url': 'https://azw-nx-fdmdev01.int.pg.com/api/',
        },
        'nx-q.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-Q',
            'nexus': 'NEXUS-QA',
            'storage': 'storage-dev',
            'nexus_cert': 'nexus-qa.pem',
            'fpm_url': 'https://azw-fdmqa01.int.pg.com/api/',
        },
        'nx.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-MDPS',
            'nexus': 'NEXUS-MDPS',
            'storage': 'storage-prod',
            'nexus_cert': 'nexus-prod.pem',
            # 'fpm_url': 'https://azw-md-fdmprd01.int.pg.com/api',
            'fpm_url': 'https://azw-fdmprod01.int.pg.com/api',
        }
    }

    def __init__(self, environment=environment, download_cert: bool = True):
        print('Instantitiating MmdaConfig Class...')
        print(f'Environment: {environment}')

        self.environment = get_credential("ENVIRONMENT")
        self.config = self.config_map.get(self.environment)
        self.client_id = get_credential("AZURE_CLIENT_ID")
        self.client_secret = get_credential("AZURE_CLIENT_SECRET")
        self.tenant_id = get_credential("AZURE_TENANT_ID")
        self.keyvault = get_credential("KEYVAULT")
        # self.enovia_env = self.config.get('enovia_env')

        # Secrets
        self.labvantage = self.get_secret_value(self.config['nexus'])

        # Labvantage (Oracle) Database Credentials
        self.labvantage_database_username = self.labvantage.get('user')
        self.labvantage_database_password = self.labvantage.get('password')
        self.labvantage_database_server = self.labvantage.get('server')
        self.labvantage_database_port = self.labvantage.get('port')
        self.labvantage_database_sid = self.labvantage.get('sid')
        self.labvantage_database_service_name = self.labvantage.get('service_name')
        self.labvantage_rest_token = self.labvantage.get('token').replace('Token ', '')

        # Enovia Credentials
        self.fpm_url = self.config.get('fpm_url')
        # Storage
        md_storage_name = self.config['storage']
        sa_secret = self.get_secret_value(md_storage_name)
        self.sa_account = sa_secret.get('sa_account')
        self.sa_account_key = sa_secret.get('sa_account_key')
        self.nexus_cert = self.config.get('nexus_cert')
        if download_cert:
            self.nexus_cert_path = self.download_blob_from_sa('certs', self.nexus_cert) if not RUN_LOCAL else None

    def download_blob_from_sa(self, container, blob):
        """
        This function is designed to pick a blob from specified container by name and save it in a temp file.
        """
        account_url = f'https://{self.sa_account}.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": self.sa_account,
                                                            "account_key": self.sa_account_key})
        blob_client = blob_service_client.get_blob_client(container=container, blob=blob)
        print(f'Blob Client created...')
        try:
            blob_data = blob_client.download_blob().readall()
            print('Blob downloaded...')
            temp_dir = tempfile.gettempdir()  # sys temp
            temp_file_path = os.path.join(temp_dir, blob)
            with open(temp_file_path, 'wb') as temp_file:
                print(f'Writing {blob} to {temp_file_path}...')
                temp_file.write(blob_data)
                print(f'Certification from blob {blob} saved in {temp_file_path}!')
            return temp_file_path
        except Exception as e:
            print(f'Failed to load blob {blob}: ' + str(e))

    def get_secret_value(self, secret_name):
        print('looking for', secret_name)
        key_vault_url = f"https://{self.keyvault}.vault.azure.net"
        credential = ClientSecretCredential(client_id=self.client_id,
                                            client_secret=self.client_secret,
                                            tenant_id=self.tenant_id)
        client = SecretClient(vault_url=key_vault_url, credential=credential)
        secret = client.get_secret(secret_name)
        return json.loads(secret.value)

    # --- Singleton factory ---
    _instances: dict = {}
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls, download_cert: bool = True) -> 'MdmaConfig':
        """Return a cached instance, creating it on first call. Thread-safe."""
        if download_cert not in cls._instances:
            with cls._lock:
                if download_cert not in cls._instances:
                    cls._instances[download_cert] = cls(download_cert=download_cert)
        return cls._instances[download_cert]


if __name__ == "__main__":
    C = MdmaConfig()
    print('---------')
    print(C.sa_account)
    print(C.sa_account_key)
    print('---------')
    print('ENVIRONMENT', C.environment)
    # print('LV TOKEN:', f'{C.labvantage_rest_token[:4]}...')
    print('LV TOKEN:', f'{C.labvantage_rest_token}...')
    print('LV DB UN:', C.labvantage_database_username)
    print('LV DB PW:', f'{C.labvantage_database_password}...')
    print('LV DB SERVER:', C.labvantage_database_server)
    print('LV DB PORT:', C.labvantage_database_port)
    print('LV DB SID:', C.labvantage_database_sid)
    # print('SHAREPOINT LIST:', C.sharepoint_listname_usecase_01)

    # if True:
    #     import labvantage
    #     LV = labvantage.Services(mdma_config=C)

    # if INCLUDE_ENOVIA:
    #     print('ENOVIA USERNAME:', C.enovia_username)
    #     print('ENOVIA USERTN:', C.enovia_usertn)
    #     print('ENOVIA USERPASS:', f'{C.enovia_password}...')
    #     print('ENOVIA SYSNAME:', C.enovia_sysname)
    #     print('ENOVIA SYSMPASS:', f'{C.enovia_syspass}...')
    #     print('ENOVIA URL:', C.enovia_url)

    print(C.nexus_cert_path)