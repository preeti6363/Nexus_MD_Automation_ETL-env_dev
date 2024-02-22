import sys
import json
import os

from dotenv import dotenv_values
import cx_Oracle
from azure.keyvault.secrets import SecretClient
from azure.identity import ClientSecretCredential, DefaultAzureCredential, EnvironmentCredential

RUN_LOCAL = True


def get_env():
    config = dotenv_values(".env")
    env = config["ENVIRONMENT"]
    return env


class Credential:
    def __init__(self, makedsn1, makedsn2, makedsn3, url, user, password, category_tag):
        self.makedsn1 = makedsn1
        self.makedsn2 = makedsn2
        self.makedsn3 = makedsn3
        self.url = url
        self.user = user
        self.password = password
        self.category_tag = category_tag

    def get_engine(self):
        return 'oracle://' + self.user + ':' + self.password + '@' + self.makedsn1 + ':' + self.makedsn2 + '/' + self.makedsn3


class MD_Load_Key():
    'Creating correct MDLoadKey'

    md_folder_path = os.path.abspath('..\\..\\MD_ETL\\')
    path = os.path.abspath("{}\\output\\ /".format(md_folder_path)).rstrip(" ")
    az_path = 'output'
    cDrive = os.path.abspath("{}\\cmtInput\\ /".format(md_folder_path)).rstrip(" ")
    log_path = os.path.abspath("{}\\log\\ /".format(md_folder_path)).rstrip(" ")
    az_log = 'log'
    test_path = os.path.abspath("{}\\test\\ /".format(md_folder_path)).rstrip(" ")
    az_test = 'test'
    input_path = os.path.abspath("{}\\input\\ /".format(md_folder_path)).rstrip(" ")
    load_template_path = os.path.abspath("{}\\loadTemplates\\ /".format(md_folder_path)).rstrip(" ")

    cx_Oracle.init_oracle_client(lib_dir=r"{}\instantclient_21_9".format(md_folder_path))

    # Load Template Inputs
    load_template_input = 'TestMethods_BJIC_BabyFem_LoadTemplate_wave2 (2)' + '.xlsx'
    load_template_tab_TM = 'BJIC_BabyFem_TESTMETHOD_New'
    load_template_tab_SPEC = ''
    load_template_tab_SP = ''
    load_template_tab_PRD = ''
    load_template_tab_PRDV = ''

    # import function paths
    etl_path = 'C:\\FPDLA\\Nexus_MD_Automation_ETL\\'
    fpm_path = 'C:\\FPDLA\\Nexus_MD_Automation_ETL\\nexus-fpm-Dev-0.0\\App'
    cmt_path = 'C:\\FPDLA\\Nexus_MD_Automation_ETL\\NEXUS_CMT_CHECKER\\'
    sys.path = ['', etl_path, fpm_path, cmt_path] + sys.path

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

        print('Instantitiating MD Load Key Class...')
        self.environment = environment
        self.config = self.config_map[environment]
        self.sas_token = self.get_credential('SAS_TOKEN')

        # keyvault name
        self.__keyvault_name = 'mdauto'

        # secret names
        nx_secret_name = self.config['nx']
        mssql_secret_name = self.config['mssql']
        nexus_secret_name = self.config['nexus']

        # secrets
        nx_secret = json.loads(self.get_keyvault_secret(nx_secret_name))
        mssql_secret = json.loads(self.get_keyvault_secret(mssql_secret_name))
        nexus_secret = json.loads(self.get_keyvault_secret(nexus_secret_name))

        # API_Load
        sa_secret = json.loads(self.get_keyvault_secret('storage'))
        self.sa_account = sa_secret.get('sa_account')
        self.azure_storage_account = sa_secret.get('sa_account')
        self.sa_account_key = sa_secret.get('sa_account_key')
        self.azure_container_name = 'output'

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
        sid = creds.get('sid')
        url = creds.get('url')
        user = creds.get('user')
        password = creds.get('password')
        category_tag = creds.get('tag')
        envir = Credential(server, port, sid, url, user, password, category_tag)
        self.ref_cred = envir
        self.dest_cred = envir
        self.def_cred = envir
        self.cmt_cred = envir
        self.Token_id = 'Token ' + creds.get('token')
        dsn_tns = cx_Oracle.makedsn(server, port, sid)
        self.conn = cx_Oracle.connect(user=user, password=password, dsn=dsn_tns, encoding='UTF-8')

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
        print(conn_prod_creds)
        dsn_tns = cx_Oracle.makedsn(server, port, sid)
        conn_prod = cx_Oracle.connect(user=username, password=password, dsn=dsn_tns, encoding='UTF-8')
        return conn_prod

    # Method for closing the database connection.
    def close_connection(self):
        self.conn.close()
        self.conn_prod.close()


if __name__ == '__main__':
    # key = MD_Load_Key()


    def get_certificate_from_blob():
        """
        This function is designed to pick a blob from 'certs' container by name and save it in a temp file.
        """
        account_url = f'https://fpdlasadev.blob.core.windows.net'
        blob_service_client = BlobServiceClient(account_url=account_url,
                                                credential={"account_name": creds['sa_account'],
                                                            "account_key": creds['sa_account_key']})
        blob_client = blob_service_client.get_blob_client(container='certs', blob='dev.cert')
        print(f'Blob Client created...')
        blob_data = blob_client.download_blob().readall()
        print(blob_data.decode('utf-8'))


    get_certificate_from_blob()

    # print({
    #     'sa_account': key.sa_account,
    #     'sa_account_key': key.sa_account_key,
    # })

    # nx = {
    #     'server': key.makedsn1_nexus,
    #     'port': key.makedsn2_nexus,
    #     'sid': key.makedsn3_nexus,
    #     'password': key.password_nexus,
    #     'login_password': key.login_password
    # }
    # print(nx)
    #
    # print(key.server)
    # print(key.database)
    # print(key.user_azw)
    # print(key.password_azw)
    # print(key.redirect_url)
    #
    # mssql = {
    #     'server': key.server,
    #     'database': key.database,
    #     'user_azw': key.user_azw,
    #     'password_azw': key.password_azw,
    #     'redirect_url': key.redirect_url
    # }
    # print(mssql)
    #
    # # test conn
    # print(key.conn)
    # result = 'Connection' in str(key.conn)
    # print(result)
