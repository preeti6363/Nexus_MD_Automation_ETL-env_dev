# # Oracle Staging Services.  Manages all the interactions between the oracle server and this program.
#
# from cryptography.fernet import Fernet
# import cx_Oracle
# from datetime import date
# import logging
# import math
# import pandas as pd
# import os
# import sys
# # ROOT_PATH = 'NEXUS_MD_AUTOMATION_ETL'
# # sys.path.append(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..', ROOT_PATH)))
#
# import time
# import traceback
# from MDAutomation_ETL.MD_Load_Key import MD_Load_Key
# import secrets as s
#
#
# # Class for commonly used methods.
# class Services:
#     key = MD_Load_Key()
#     #os.chdir(key.ch_dir)
#
#     lib_dir = key.ch_dir
#
#     try:
#         cx_Oracle.init_oracle_client(lib_dir=lib_dir)
#     except Exception as err:
#         print("Error connecting: cx_Oracle.init_oracle_client()")
#         print(err);
#         sys.exit(1);
#
#     def __init__(self):
#         print('Instantiated an instance of the the Oracle "Services" class.')
#         # self.conn_mdps = self.__get_connection_mdps()
#         # self.conn_prod = self.__get_connection_prod()
#         self.today = date.today()
#
#         # Once a record is older than this date, it will be removed in the WS tables.
#         # self.record_retention_days = 1 # 155 previous
#
#     # Establish a server connection to MDPS.
#     def __get_connection_mdps(self):
#         # Instantiate Server Configuration Class Info.
#         server = self.key.get_keyvault_secret("MDPS-SERVER")
#         port = self.key.get_keyvault_secret("MDPS-PORT")
#         sid = self.key.get_keyvault_secret("MDPS-SID")
#         username = self.key.get_keyvault_secret("PROD-USERNAME")
#         password = self.key.get_keyvault_secret("PROD-PASSWORD")
#         # dsn_tns = cx_Oracle.makedsn('server', 'port', 'sid')
#         dsn_tns = cx_Oracle.makedsn(server, port, sid)
#
#         conn_mdps = cx_Oracle.connect(user=username, password=password, dsn=dsn_tns, encoding='UTF-8')
#
#         return conn_mdps
#
#     def __get_connection_prod(self):
#         # Instantiate Server Configuration Class Info.
#         server = self.key.get_keyvault_secret("PROD-SERVER")
#         port = self.key.get_keyvault_secret("PROD-PORT")
#         sid = self.key.get_keyvault_secret("PROD-SID")
#         username = self.key.get_keyvault_secret("PROD-USERNAME")
#         password = self.key.get_keyvault_secret("PROD-PASSWORD")
#
#         # dsn_tns = cx_Oracle.makedsn('server', 'port', 'sid')
#         dsn_tns = cx_Oracle.makedsn(server, port, sid)
#
#         conn_prod = cx_Oracle.connect(user=username, password=password, dsn=dsn_tns, encoding='UTF-8')
#
#         return conn_prod
#
#     def decrypt(self, encrypted_secret, key):
#         s = encrypted_secret
#         s = s.encode()
#         f = Fernet(key)
#         s = f.decrypt(s)
#         s = s.decode()
#         return s
#
#     # Method for closing the database connection.
#     def close_connection(self):
#         self.conn_mdps.close()
#         self.conn_prod.close()
#
#     # Query database passing in a list of values to go into the in statement.
#     def query_to_df(self, conn, sql_in):
#         try:
#             df = pd.read_sql_query(sql=sql_in, con=conn)
#             # print("Try")
#
#         except Exception as e:
#             print("Exception")
#             print(traceback.format_exc())
#             print(e)
#             print(sql_in)
#             logging.warning('oracle.query_to_df e=' + str(e) + ' sql=' + sql_in)
#             quit()
#
#         return df
