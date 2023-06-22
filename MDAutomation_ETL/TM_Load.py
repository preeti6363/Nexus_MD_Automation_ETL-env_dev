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


class TM_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger

    def tm_load(self, workitem_table, workitemitem_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, help, test, site_info, key, logger):
        workitem_parent_key_fail = pd.DataFrame(columns = workitem_table.columns)
        workitemitem_parent_key_fail = pd.DataFrame(columns = workitemitem_table.columns)
        instrument_parent_key_fail = pd.DataFrame(columns = instrument_frame_table.columns)
        reagent_parent_key_fail = pd.DataFrame(columns = reagent_frame_table.columns)
        attribute_parent_key_fail = pd.DataFrame(columns = attribute_frame_table.columns)
        workitem_integrity_fail = pd.DataFrame(columns = workitem_table.columns)
        workitemitem_integrity_fail = pd.DataFrame(columns = workitemitem_table.columns)
        instrument_integrity_fail = pd.DataFrame(columns = instrument_frame_table.columns)
        reagent_integrity_fail = pd.DataFrame(columns = reagent_frame_table.columns)
        attribute_integrity_fail = pd.DataFrame(columns = attribute_frame_table.columns)

        # Remove Category Columm
        if ('Category' in workitem_table.columns):
            workitem_table = workitem_table.drop(['Category'], axis = 1)

        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'
        
        handler = logging.FileHandler(key.log_path+"workitem_table.log")
        
        logger.addHandler(handler)
        
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load Workitem Table of Length ', len(workitem_table))
        workitem_table = workitem_table.drop_duplicates()
        for i in range(len(workitem_table)):
            try:
                workitem_table.iloc[i:i+1].to_sql(name = 'workitem', con=connection, if_exists = 'append', index = False, index_label = {'WORKITEMID', 'WORKITEMVERSIONID'}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'NUMREPEATS' : Integer, 'AUDITSEQUENCE' : Integer, 'QUANTITY' : Integer, 'DUEDTOFFSET' : Integer})
            except exc.IntegrityError as e:
                workitem_integrity_fail = workitem_integrity_fail.append(workitem_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'workitem'))
                workitem_parent_key_fail = workitem_parent_key_fail.append(workitem_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(workitem_integrity_fail, 'workitem_integrity_fail')
        help.excel(workitem_parent_key_fail, 'workitem_parent_key_fail')

        #WORKITEMITEM LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"workitemitem_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load Workitemitem Table of Length ', len(workitemitem_table))
        for i in range(len(workitemitem_table)):
            try:
                workitemitem_table.iloc[i:i+1].to_sql(name = 'workitemitem', con=connection, if_exists = 'append', index = False, index_label = {'WORKITEMID', 'WORKITEMVERSIONID', 'WORKITEMITEMID'}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'REPEATCOUNT' : Integer, 'AUDITSEQUENCE' : Integer, 'MAXACTIVITYSIZE' : Integer, 'USERSEQUENCE' : Integer})
            except exc.IntegrityError as e:
                workitemitem_integrity_fail = workitemitem_integrity_fail.append(workitemitem_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'workitemitem'))
                workitemitem_parent_key_fail = workitemitem_parent_key_fail.append(workitemitem_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(workitemitem_integrity_fail, 'workitemitem_integrity_fail')
        help.excel(workitemitem_parent_key_fail, 'workitemitem_parent_key_fail')

        #WORKINSTRUMENT LOAD
        help.excel(instrument_frame_table,"Loading_instrument_frame_table")
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"workInstrument_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        instrument_frame_table = instrument_frame_table.drop_duplicates()
        print('Load workinstrument Table of Length ', len(instrument_frame_table))
        for i in range(len(instrument_frame_table)):
            try:
                instrument_frame_table.iloc[i:i+1].to_sql(name = 'workiteminstrument', con=connection, if_exists = 'append', index = False, index_label = {'WORKITEIMID','WORKITEMVERSIONID','WORKITEMINSTRUMENTID'}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'WORKITEMVERSIONID' : NUMBER, 'INSTRUMENTCOUNT' : NUMBER, 'USERSEQUENCE' : NUMBER, 'WORKITEMINSTRUMENTITEMID' : NUMBER})
            except exc.IntegrityError as e:
                instrument_integrity_fail = instrument_integrity_fail.append(instrument_frame_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'instrument'))
                instrument_parent_key_fail = instrument_parent_key_fail.append(instrument_frame_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(instrument_integrity_fail, 'instrument_integrity_fail')
        help.excel(instrument_parent_key_fail, 'instrument_parent_key_fail')



        #REAGENTS LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"workItemReagentType_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        reagent_frame_table = reagent_frame_table.drop_duplicates()
        print('Load reagent Table of Length ', len(reagent_frame_table))
        for i in range(len(reagent_frame_table)):
            try:
                #reagent_frame_table.iloc[i:i+1].to_sql(name = 'WORKITEMREAGENTTYPE', con=connection, if_exists = 'append', index = False, index_label = {'WORKITEIMID','WORKITEMVERSIONID','WORKITEMREAGENTTYPEID'}, method = None,dtype={'CREATEDT': Date, 'MODDT' : Date, 'WORKITEMVERSIONID' : NUMBER, 'REAGENTTYPEITEMID' : NUMBER, 'USERSEQUENCE' : NUMBER})
                reagent_frame_table.iloc[i:i+1].to_sql(name = 'workitemreagenttype', con=connection, if_exists = 'append', index = False, index_label = {'WORKITEIMID','WORKITEMVERSIONID','REAGENTTYPEID'}, method = None,dtype={'CREATEDT': Date, 'MODDT' : Date, 'WORKITEMVERSIONID' : NUMBER, 'REAGENTTYPEITEMID' : NUMBER, 'USERSEQUENCE' : NUMBER})
            except exc.IntegrityError as e:
                reagent_integrity_fail = reagent_integrity_fail.append(reagent_frame_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'reagent'))
                reagent_parent_key_fail = reagent_parent_key_fail.append(reagent_frame_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(reagent_integrity_fail, 'reagent_integrity_fail')
        help.excel(reagent_parent_key_fail, 'reagent_parent_key_fail')



        #ATTRIBUTES LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"SDIAttribute_table.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        reagent_frame_table = reagent_frame_table.drop_duplicates()
        print('Load attribute Table of Length ', len(attribute_frame_table))
        for i in range(len(attribute_frame_table)):
            try:
                attribute_frame_table.iloc[i:i+1].to_sql(name = 'sdiattribute', con=connection, if_exists = 'append', index = False, index_label = {}, method = None, dtype={'CREATEDT': Date, 'MODDT' : Date, 'ATTRIBUTEINSTANCE' : NUMBER, 'NUMERICVALUE' : NUMBER, 'DEFAULTNUMERICVALUE' : NUMBER, 'USERSEQUENCE' : NUMBER, 'AUDITSEQUENCE' : NUMBER, 'SOURCEATTRIBUTEINSTANCE' : NUMBER})
            except exc.IntegrityError as e:
                attribute_integrity_fail = attribute_integrity_fail.append(attribute_frame_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'attribute'))
                attribute_parent_key_fail = attribute_parent_key_fail.append(attribute_frame_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        conn.close()

        help.excel(attribute_integrity_fail, 'attribute_integrity_fail')
        help.excel(attribute_parent_key_fail, 'attribute_parent_key_fail')

        logger.removeHandler(handler)
