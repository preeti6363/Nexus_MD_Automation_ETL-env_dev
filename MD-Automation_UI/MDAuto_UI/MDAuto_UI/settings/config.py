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
        }
    }

    def __init__(self, environment=get_env()):

       # print('Fetching configs...')
        self.environment = environment
        self.config = self.config_map[environment]

        # keyvault name
        self.__keyvault_name = 'mdauto'

        # secret names
        nx_secret_name = self.config['nx']
        mssql_secret_name = self.config['mssql']
        nexus_secret_name = self.config['nexus']

        # secrets
        self.nx_secret = json.loads(self.get_keyvault_secret(nx_secret_name))
        self.mssql_secret = json.loads(self.get_keyvault_secret(mssql_secret_name))
        self.nexus_secret = json.loads(self.get_keyvault_secret(nexus_secret_name))

        #print('done.')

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
        credential = None
        if RUN_LOCAL:
            config = dotenv_values(".env")
            credential = config[name]
        else:
            credential = os.environ.get(name)
        return credential

    def get_credentials(self, *args):
        creds = [self.get_credential(arg) for arg in args]
        return creds

    @staticmethod
    def get_credential(name):
        config = dotenv_values(".env")
        credential = config[name]
        return credential

    @staticmethod
    def extract_hostname(server):
        hostname = server.split('//')[1].split(':')[0]
        return hostname

if __name__ == '__main__':
    config = Config()
    print(config.mssql_secret)
    print(config.nexus_secret)

