import json
import os

from dotenv import dotenv_values
from azure.keyvault.secrets import SecretClient
from azure.identity import ClientSecretCredential, DefaultAzureCredential

RUN_LOCAL = True


def get_env():
    config = dotenv_values(".env")
    env = config["ENVIRONMENT"]
    return env


def build_oracle_database_config(credentials):
    service_name = credentials.get('service_name')
    if service_name:
        return {
            'NAME': f"//{credentials['server']}:{credentials['port']}/{service_name}",
            'HOST': '',
            'PORT': '',
        }

    sid = credentials.get('sid')
    if not sid:
        raise ValueError('Oracle credentials must include either service_name or sid.')
    return {
        'NAME': sid,
        'HOST': credentials['server'],
        'PORT': credentials['port'],
    }


class Config():
    # config map
    config_map = {
        'nx-d.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-DEV',
            'nexus': 'NEXUS-D'
        },
        'nx-q.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-Q',
            'nexus': 'NEXUS-QA'
        },
        'nx-m.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-MDPS',
            'nexus': 'NEXUS-MDPS'
        },
        'nx-t.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-TST',
            'nexus': 'NEXUS-TST'
        }
    }

    def __init__(self, environment=None):
        if environment is None:
            environment = get_env()
        self.environment = environment
        self.config = self.config_map[environment]
        self.__keyvault_name = 'mdauto'
        # Secrets are fetched lazily on first access to avoid network calls at startup
        self._mssql_secret = None
        self._nexus_secret = None

    @property
    def mssql_secret(self):
        if self._mssql_secret is None:
            print('Fetching MSSQL secret...')
            self._mssql_secret = json.loads(self.get_keyvault_secret(self.config['mssql']))
        return self._mssql_secret

    @property
    def nexus_secret(self):
        if self._nexus_secret is None:
            print('Fetching Nexus secret...')
            self._nexus_secret = json.loads(self.get_keyvault_secret(self.config['nexus']))
        return self._nexus_secret

    def get_keyvault_secret(self, secret_name):
        key_vault_url = "https://kv-{key_vault_name}.vault.azure.net".format(key_vault_name=self.__keyvault_name)
        # credential = EnvironmentCredential()
        if RUN_LOCAL:
            client_id, client_secret, tenant_id = self.get_credentials(
                "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET", "AZURE_TENANT_ID"
            )
            credential = ClientSecretCredential(client_id=client_id,
                                                client_secret=client_secret,
                                                tenant_id=tenant_id)
        else:
            credential = DefaultAzureCredential()
        client = SecretClient(vault_url=key_vault_url, credential=credential)
        secret = client.get_secret(secret_name)
        return secret.value

    @staticmethod
    def get_credential(name):
        if RUN_LOCAL:
            config = dotenv_values(".env")
            credential = config.get(name)
        else:
            credential = os.environ.get(name)
        return credential

    def get_credentials(self, *args):
        creds = [self.get_credential(arg) for arg in args]
        return creds

    @staticmethod
    def extract_hostname(server):
        hostname = server.split('//')[1].split(':')[0]
        return hostname

if __name__ == '__main__':
    config = Config()
    print(config.mssql_secret)
    print(config.nexus_secret)

