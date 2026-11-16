import sys
import json
import os
import tempfile
import threading

from dotenv import dotenv_values, load_dotenv
import oracledb
import sqlalchemy as sa
from azure.keyvault.secrets import SecretClient
from azure.identity import ClientSecretCredential, DefaultAzureCredential, EnvironmentCredential

RUN_LOCAL = True
NEXUS_SCHEMA = 'LV_SENSORY_PROD'
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'), override=True)


def get_env():
    config = dotenv_values(".env")
    env = config["ENVIRONMENT"]
    return env


class Credential:
    def __init__(self, makedsn1, makedsn2, makedsn3, url, user, password, category_tag, use_service_name=False):
        self.makedsn1 = makedsn1
        self.makedsn2 = makedsn2
        self.makedsn3 = makedsn3
        self.url = url
        self.user = user
        self.password = password
        self.category_tag = category_tag
        self.use_service_name = use_service_name

    def get_dsn(self):
        connection_name = {'service_name': self.makedsn3} if self.use_service_name else {'sid': self.makedsn3}
        return oracledb.makedsn(self.makedsn1, self.makedsn2, **connection_name)

    def get_engine(self):
        if not self.use_service_name:
            dsn = oracledb.makedsn(
                self.makedsn1,
                int(self.makedsn2),
                sid=self.makedsn3,
            )
            return sa.engine.URL.create(
                'oracle+oracledb',
                username=self.user,
                password=self.password,
                host=dsn,
            )

        return sa.engine.URL.create(
            'oracle+oracledb',
            username=self.user,
            password=self.password,
            host=self.makedsn1,
            port=int(self.makedsn2),
            query={'service_name': self.makedsn3},
        )

    def set_current_schema(self, connection):
        statement = f'ALTER SESSION SET CURRENT_SCHEMA = {NEXUS_SCHEMA}'
        execute_driver_sql = getattr(connection, 'exec_driver_sql', None)
        if callable(execute_driver_sql):
            execute_driver_sql(statement)
            return

        cursor = connection.cursor()
        try:
            cursor.execute(statement)
        finally:
            cursor.close()


class MD_Load_Key():
    'Creating correct MDLoadKey'

    md_folder_path = os.path.abspath('..\\..\\MD_ETL\\')
    path = str(tempfile.gettempdir()) + '\\'
    az_path = 'output'
    az_log = 'log'
    az_test = 'test'
    az_input = 'input'

    oracledb.init_oracle_client(lib_dir=os.getenv('ORACLE_HOME'))

    # config map
    config_map = {
        'nx-d.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-DEV',
            'nexus': 'NEXUS-D',
            'storage': 'storage-dev'
        },
        'nx-q.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-Q',
            'nexus': 'NEXUS-QA',
            'storage': 'storage-dev'
        },
        'nx-m.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-MDPS',
            'nexus': 'NEXUS-MDPS',
            'storage': 'storage-prod'
        },
        'nx-t.pg.com': {
            'nx': 'NX-CREDS',
            'mssql': 'MSSQL-TST',
            'nexus': 'NEXUS-TST',
            'storage': 'storage-dev'
        }
    }

    def __init__(self, environment=None):
        if environment is None:
            environment = get_env()
        print('Instantitiating MD Load Key Class...')
        self.environment = environment
        self.config = self.config_map[environment]
        # self.sas_token = self.get_credential('SAS_TOKEN')

        # keyvault name
        self.__keyvault_name = 'mdauto'
        self.__storage_account = self.config['storage']

        # secret names
        nx_secret_name = self.config['nx']
        mssql_secret_name = self.config['mssql']
        nexus_secret_name = self.config['nexus']
        md_storage_name = self.config['storage']

        # secrets
        nx_secret = json.loads(self.get_keyvault_secret(nx_secret_name))
        mssql_secret = json.loads(self.get_keyvault_secret(mssql_secret_name))
        nexus_secret = json.loads(self.get_keyvault_secret(nexus_secret_name))

        # API_Load
        sa_secret = json.loads(self.get_keyvault_secret(md_storage_name))
        self.sa_account = sa_secret.get('sa_account')
        self.sa_account_key = sa_secret.get('sa_account_key')

        # set connections
        self._set_connection_nx(nx_secret)
        self._set_connection_mssql(mssql_secret)
        self._set_connection_nexus(nexus_secret)

    def _set_connection_nx(self, creds):
        self.makedsn1_nexus = creds.get('server')
        self.makedsn2_nexus = creds.get('port')
        self.makedsn3_nexus = creds.get('sid')
        self.url = None
        self.user_nexus = creds.get('user')
        self.password_nexus = creds.get('password')
        self.category_tag_nexus = creds.get('password')
        nx = Credential(self.makedsn1_nexus, self.makedsn2_nexus, self.makedsn3_nexus, self.url, self.user_nexus,
                        self.password_nexus,
                        self.category_tag_nexus)
        self.source_cred = nx
        self.login_password = creds.get("login-password")

    def _set_connection_mssql(self, creds):
        self.server = creds.get('server')
        self.database = creds.get('database')
        self.user_azw = creds.get('user_azw')
        self.password_azw = creds.get('password_azw')
        self.redirect_url = creds.get('redirect_url')

    def _set_connection_nexus(self, creds):
        server = creds.get('server')
        port = creds.get('port')
        service_name = creds.get('service_name')
        sid = creds.get('sid')
        connection_name = service_name or sid
        if not connection_name:
            raise ValueError('Nexus credentials must include either service_name or sid.')
        url = creds.get('url')
        user = creds.get('user')
        password = creds.get('password')
        category_tag = creds.get('tag')
        envir = Credential(
            server, port, connection_name, url, user, password, category_tag,
            use_service_name=bool(service_name),
        )
        self.ref_cred = envir
        self.dest_cred = envir
        self.def_cred = envir
        self.cmt_cred = envir
        self.Token_id = creds.get('token') if 'Token' in creds.get('token') else 'Token ' + creds.get('token')
        oracle_db = sa.create_engine(envir.get_engine())

        self.conn = oracle_db.connect()
        envir.set_current_schema(self.conn)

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

    # --- Singleton factory ---
    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> 'MD_Load_Key':
        """Return a cached instance, creating it on first call. Thread-safe."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def conn_prod(self):
        # Instantiate Server Configuration Class Info.
        server = self.get_keyvault_secret("PROD-SERVER")
        port = self.get_keyvault_secret("PROD-PORT")
        sid = self.get_keyvault_secret("PROD-SID")
        username = self.get_keyvault_secret("PROD-USERNAME")
        password = self.get_keyvault_secret("PROD-PASSWORD")
        conn_prod_creds = {
            'server': server,
            'port': port,
            'sid': sid,
            'username': username,
            'password': password,
        }
        dsn_tns = oracledb.makedsn(server, port, sid)
        conn_prod = oracledb.connect(user=username, password=password, dsn=dsn_tns, encoding='UTF-8')
        return conn_prod

    # Method for closing the database connection.
    def close_connection(self):
        self.conn.close()
        self.conn_prod.close()


if __name__ == '__main__':
    pass
