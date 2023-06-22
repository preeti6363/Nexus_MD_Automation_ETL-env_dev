import os
import cx_Oracle
import sys
from datetime import date
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine


from sqlalchemy.dialects.oracle import \
            BFILE, BLOB, CHAR, CLOB, DATE, \
            DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
            NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
            VARCHAR2

from sqlalchemy.types import Integer, Text, String, DateTime, Date

today = date.today()
#PB_EDIT LOGGING IMPORTS
import logging


class SP_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger

    def sp_load(self, samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, param_limits_table, help, test, site_info, key, logger):
        # Remove Category Columm
        if ('Category' in samplingplan_table.columns):
            samplingplan_table = samplingplan_table.drop(['Category'], axis = 1)
        
        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'
        #PB_EDIT SAMPLINGPLAN LOAD
        samplingplan_table = samplingplan_table.drop_duplicates()

        handler = logging.FileHandler(key.log_path+"samplingplan_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load s_samplingplan of Length ', len(param_limits_table))
        for i in range(len(samplingplan_table)):
            try:
                samplingplan_table.iloc[i:i+1].to_sql(name = 's_samplingplan', con=connection, if_exists = 'append', index = False, index_label = {'S_SAMPLINGPLANID'}, method = None, dtype={'USERSEQUENCE': Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date, 'VERSIONAPPROVEDDT' : Date, 'VERSIONEFFECTIVEDATE' : Date, 'U_PKGQUANTITY' : Integer}) 
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'S_SAMPLINGPLAN'))
                samplingplan_table.iloc[i:i+1].to_csv(key.path + 'failed_S_SAMPLINGPLAN_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
        conn.close()

        # PB_EDIT PROCESSSTAGE LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"processstage_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load processstage_table of Length ', len(processstage_table))
        for i in range(len(processstage_table)):
            try:
                processstage_table.iloc[i:i+1].to_sql(name = 's_processstage', con=connection, if_exists = 'append', index = False, index_label = {'S_SAMPLINGPLANID', 'S_PROCESSSTAGEID'}, method = None, dtype={'REPEATCOUNT': Integer, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date}) 
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'S_PROCESSSTAGE'))
                processstage_table.iloc[i:i+1].to_csv(key.path + 'failed_S_PROCESSSTAGE_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
        conn.close()

        # PB_EDIT SPDETAIL LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"spdetail_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load spdetail_table of Length ', len(spdetail_table))
        for i in range(len(spdetail_table)):
            try:
                spdetail_table.iloc[i:i+1].to_sql(name = 's_spdetail', con=connection, if_exists = 'append', index = False, index_label = {'S_SAMPLINGPLANID', 'SAMPLINGPLANDETAILNO'}, method = None, dtype={'S_SAMPLINGPLANDETAILNO': Integer, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date})  
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'S_SPDETAIL'))
                spdetail_table.iloc[i:i+1].to_csv(key.path + 'failed_S_SPDETAIL_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
        conn.close()

        # PB_EDIT SPITEM LOAD  
        logger.removeHandler(handler) 
        handler = logging.FileHandler(key.log_path+"spitem_table.log")
        logger.addHandler(handler)
        print('Load spitem_table of Length ', len(spitem_table))
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()

        for i in range(len(spitem_table)):
            try:
                spitem_table.iloc[i:i+1].to_sql(name = 's_spitem', con=connection, if_exists = 'append', index = False, index_label = {'S_SAMPLINGPLANID',  'S_SAMPLINGPLANITEMNO'}, method = None, dtype={'S_SAMPLINGPLANITEMNO': Integer, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date})
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'S_SPITEM'))
                spitem_table.iloc[i:i+1].to_csv(key.path + 'failed_S_SPITEM_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
        conn.close()

        # PB_EDIT SPDETAILITEM LOAD  
        logger.removeHandler(handler) 
        handler = logging.FileHandler(key.log_path+"spdetailitem_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load spdetailitem_table of Length ', len(spdetailitem_table))
        for i in range(len(spdetailitem_table)):
            try:
                spdetailitem_table.iloc[i:i+1].to_sql(name = 's_spdetailitem', con=connection, if_exists = 'append', index = False, index_label = {'S_SAMPLINGPLANID', 'S_SAMPLINGPLANVERSIONID', 'S_SAMPLINGPLANDETAILNO','S_SAMPLINGPLANITEMNO'}, method = None, dtype={'S_SAMPLINGPLANDETAILNO': Integer, 'S_SAMPLINGPLANITEMNO' : Integer, 'USERSEQUENCE' : Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date}) 
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'S_SPDETAILITEM'))
                spdetailitem_table.iloc[i:i+1].to_csv(key.path + 'failed_S_SPDETAILITEM_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
        conn.close()
        logger.removeHandler(handler)
