import os
import cx_Oracle
from datetime import date
import sqlalchemy as sa
import sys
from sqlalchemy import exc
from sqlalchemy import create_engine
import logging
from sqlalchemy.dialects.oracle import \
            BFILE, BLOB, CHAR, CLOB, DATE, \
            DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
            NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
            VARCHAR2

from sqlalchemy.types import Integer, Text, String, DateTime, Date

today = date.today()
class Prod_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger

    def prod_load(self, prod_frame, key, logger):
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'

        # Remove Category Columm
        if ('Category' in prod_frame.columns):
            prod_frame = prod_frame.drop(['Category'], axis = 1)
        
        #PRODUCT LOAD
        handler = logging.FileHandler(key.log_path+"prod_table.log")
        logger.addHandler(handler)
        
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('prod_frame_load of length: ', len(prod_frame))
        for i in range(len(prod_frame)):
            try:
                prod_frame.iloc[i:i+1].to_sql(name = 's_product', con=connection, if_exists = 'append', index = False, index_label = 'S_PRODUCTID', method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'AUDITSEQUENCE' : Integer, 'S_PRODUCTVERSIONID' : Integer })
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'s_product'))
                prod_frame.iloc[i:i+1].to_csv(key.path + 'failed_s_product_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)

        conn.close()
        logger.removeHandler(handler)