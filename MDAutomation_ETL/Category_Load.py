import os
import cx_Oracle
from datetime import date
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine
import logging
import sys
import pandas as pd
from sqlalchemy.dialects.oracle import \
            BFILE, BLOB, CHAR, CLOB, DATE, \
            DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
            NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
            VARCHAR2

from sqlalchemy.types import Integer, Text, String, DateTime, Date

today = date.today()    
        
class Category_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger

    def category_load(self, category_table, categoryitem_table, help, test, site_info, key, logger):
        # instantiate report dataframes
        category_parent_key_fail = pd.DataFrame(columns = category_table.columns)
        categoryitem_parent_key_fail = pd.DataFrame(columns = categoryitem_table.columns)
        category_integrity_fail = pd.DataFrame(columns = category_table.columns)
        categoryitem_integrity_fail = pd.DataFrame(columns = categoryitem_table.columns)
        
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'
        
        handler = logging.FileHandler(key.log_path+"category_table.log")
        
        logger.addHandler(handler)
        
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load category Table of Length ', len(category_table))
        category_table = category_table.drop_duplicates()
        for i in range(len(category_table)):
            try:
                category_table.iloc[i:i+1].to_sql(name = 'category', con=connection, if_exists = 'append', index = False, index_label = {'CATEGORYID', 'SDCID'}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer})
            except exc.IntegrityError as e:
                category_integrity_fail = category_integrity_fail.append(category_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'category'))
                category_parent_key_fail = category_parent_key_fail.append(category_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(category_integrity_fail, 'category_integrity_fail')
        help.excel(category_parent_key_fail, 'category_parent_key_fail')


        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"categoryitem_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load categoryitem Table of Length ', len(categoryitem_table))
        for i in range(len(categoryitem_table)):
            try:
                categoryitem_table.iloc[i:i+1].to_sql(name = 'categoryitem', con=connection, if_exists = 'append', index = False, index_label = {'CATEGORYID', 'SDCID', 'KEYID1'}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer})
            except exc.IntegrityError as e:
                categoryitem_integrity_fail = categoryitem_integrity_fail.append(categoryitem_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'categoryitem'))
                categoryitem_parent_key_fail = categoryitem_parent_key_fail.append(categoryitem_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(categoryitem_integrity_fail, 'categoryitem_integrity_fail')
        help.excel(categoryitem_parent_key_fail, 'categoryitem_parent_key_fail')