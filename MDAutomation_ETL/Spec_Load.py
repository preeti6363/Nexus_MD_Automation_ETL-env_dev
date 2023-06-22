import os
import pandas as pd
import cx_Oracle
from datetime import date
import sqlalchemy as sa
from sqlalchemy import exc
from sqlalchemy import create_engine
import sys


from sqlalchemy.dialects.oracle import \
            BFILE, BLOB, CHAR, CLOB, DATE, \
            DOUBLE_PRECISION, FLOAT, INTERVAL, LONG, NCLOB, NCHAR, \
            NUMBER, NVARCHAR, NVARCHAR2, RAW, TIMESTAMP, VARCHAR, \
            VARCHAR2

from sqlalchemy.types import Integer, Text, String, DateTime, Date
today = date.today()
import logging
#PB_EDIT LOGGING IMPORTS

class Spec_Load:
    def __init__(self, help, test, site_info, key, logger):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key
        self.logger = logger
                      
    def spec_load(self, spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table, help, key, logger):
        spec_integrity_fail = pd.DataFrame(columns = spec_table.columns)
        spec_parent_key_fail = pd.DataFrame(columns = spec_table.columns)
        speclimittype_integrity_fail = pd.DataFrame(columns = specparamitems_table.columns)
        speclimittype_parent_key_fail = pd.DataFrame(columns = specparamitems_table.columns)
        specrule_integrity_fail = pd.DataFrame(columns = spec_table.columns)
        specrule_parent_key_fail = pd.DataFrame(columns = spec_table.columns)
        specparamitems_integrity_fail = pd.DataFrame(columns = spec_table.columns)
        specparamitems_parent_key_fail = pd.DataFrame(columns = spec_table.columns)        
        specparamlimits_integrity_fail = pd.DataFrame(columns = specparamlimits_table.columns)
        specparamlimits_parent_key_fail = pd.DataFrame(columns = specparamlimits_table.columns)
        #paramlimits_integrity_fail = pd.DataFrame(columns = specparamlimits_table.columns)
        #paramlimits_parent_key_fail = pd.DataFrame(columns = specparamlimits_table.columns)

        # Remove Category Columm
        if ('Category' in spec_table.columns):
            spec_table = spec_table.drop(['Category'], axis = 1)

        #os.chdir(key.ch_dir)
        os.environ['NLS_LANG'] = 'AMERICAN_AMERICA.UTF8'
        # PB_EDIT SPECLOAD
        handler = logging.FileHandler(key.log_path+"spec.log")
        logger.addHandler(handler)
        
        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        
        print('Load spec Table of Length ', len(spec_table))
        for i in range(len(spec_table)):
            try:
                spec_table.iloc[i:i+1].to_sql(name = 'spec', con=connection, if_exists = 'append', index = False, index_label = 'SPECID', method = None, dtype={'USERSEQUENCE': Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date, 'VERSIONAPPROVEDDT' : Date, 'VERSIONEFFECTIVEDT' : Date})
            except exc.IntegrityError as e:
                spec_integrity_fail = spec_integrity_fail.append(spec_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'SPEC'))
                spec_parent_key_fail = spec_parent_key_fail.append(spec_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        
        conn.close()
        

        help.excel(spec_integrity_fail, 'spec_integrity_fail')
        help.excel(spec_parent_key_fail, 'spec_parent_key_fail')

        

        #PB_EDIT SPECLIMITTYPE LOAD
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"speclimittype.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        
        print('Load speclimittype Table of Length ', len(speclimittype_table))
        for i in range(len(speclimittype_table)):
            try:
                speclimittype_table.iloc[i:i+1].to_sql(name = 'speclimittype', con=connection, if_exists = 'append', index = False, index_label = {'SPECID','LIMITTYPESEQUENCE'}, method = None, dtype={'LIMITTYPESEQUENCE': Integer, 'USERSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date, 'AUDITSEQUENCE' : Integer})
            except exc.IntegrityError as e:
                speclimittype_integrity_fail = speclimittype_integrity_fail.append(speclimittype_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'SPEC'))
                speclimittype_parent_key_fail = speclimittype_parent_key_fail.append(speclimittype_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        
        conn.close()

        help.excel(speclimittype_integrity_fail, 'speclimittype_integrity_fail')
        help.excel(speclimittype_parent_key_fail, 'speclimittype_parent_key_fail')


        #PB_EDIT SPEC RULE LOAD
        specrule_table = specrule_table.drop_duplicates()

        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"specrule.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        
        print('Load specrule Table of Length ', len(specrule_table))
        for i in range(len(specrule_table)):
            try:
                specrule_table.iloc[i:i+1].to_sql(name = 'specrule', con=connection, if_exists = 'append', index = False, index_label = {'SPECID', 'RULENO'}, method = None, dtype={'RULENO': Integer, 'USERSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date, 'AUDITSEQUENCE' : Integer})
            except exc.IntegrityError as e:
                specrule_integrity_fail = specrule_integrity_fail.append(specrule_table.iloc[i:i+1])
                logger.error("Duplicate Found", exc_info  = True)
                pass
            except:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'SPEC'))
                specrule_parent_key_fail = specrule_parent_key_fail.append(specrule_table.iloc[i:i+1])
                logger.error("Parent Key Error Found", exc_info  = True)
        
        conn.close()

        help.excel(specrule_integrity_fail, 'specrule_integrity_fail')
        help.excel(specrule_parent_key_fail, 'specrule_parent_key_fail')

        # PB_EDIT SPECPARAMITEMS
        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"specparamitems.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load specparamitems_table of Length ', len(specparamitems_table))
        for i in range(len(specparamitems_table)):
            try:
                specparamitems_table.iloc[i:i+1].to_sql(name = 'specparamitems', con=connection, if_exists = 'append', index = False, index_label = {'SPECID','PARAMLISTID', 'PARAMID', 'PARAMTYPE'}, method = None, dtype={'USERSEQUENCE': Integer, 'AUDITSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date})
            except exc.IntegrityError as e:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'SPECPARAMITEMS'))
                specparamitems_table.iloc[i:i+1].to_csv(key.path + 'failed_SPECPARAMITEMS_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
                specparamitems_integrity_fail = specparamitems_integrity_fail.append(specparamitems_table.iloc[i:i+1])
            except:
                logger.error("Other", exc_info  = True)
                specparamitems_parent_key_fail = specparamitems_parent_key_fail.append(specparamitems_table.iloc[i:i+1])
        conn.close()
        help.excel(specparamitems_integrity_fail, 'specparamitems_integrity_fail')
        help.excel(specparamitems_parent_key_fail, 'specparamitems_parent_key_fail')



        #PB_EDIT SPECPARAMLIMITS LOAD
        
        specparamlimits_table = specparamlimits_table.drop(['DATATYPES','Units'], axis = 1)

        logger.removeHandler(handler)
        handler = logging.FileHandler(key.log_path+"specparamlimits.log")
        logger.addHandler(handler)

        dsn_tns = cx_Oracle.makedsn(key.dest_cred.makedsn1, key.dest_cred.makedsn2, key.dest_cred.makedsn3)
        pool = cx_Oracle.SessionPool(dsn = dsn_tns, homogeneous = False, encoding = "UTF-8")
        conn = pool.acquire(user = self.key.dest_cred.user, password = self.key.dest_cred.password)
        oracle_db = sa.create_engine(key.dest_cred.get_engine())
        connection = oracle_db.connect()
        print('Load specparamlimits of Length ', len(specparamlimits_table))
        for i in range(len(specparamlimits_table)):
            try:
                specparamlimits_table.iloc[i:i+1].to_sql(name = 'specparamlimits', con=connection, if_exists = 'append', index = False, index_label = {'SPECID','PARAMLISTID', 'PARAMID', 'PARAMTYPE','LIMITTYPESEQUENCE'}, method = None, dtype={'LIMITTYPESEQUENCE': Integer, 'USERSEQUENCE' : Integer, 'CREATEDT' : Date, 'MODDT' : Date, 'AUDITSEQUENCE' : Integer, 'VALUE1NUM' : Integer, 'VALUE2NUM' : Integer}) # TODO unsure about these last 2 datatypes 
            except exc.IntegrityError as e:
                e = sys.exc_info()[0]
                print('ERROR:{0} / Failed to INSERT record:{1}  to table:{2}'.format(str(e), str(i),'SPECPARAMLIMITS'))
                specparamlimits_table.iloc[i:i+1].to_csv(key.path + 'failed_SPECPARAMLIMITS_table' + str(i) + '.csv')
                logger.error("Duplicate Found", exc_info  = True)
                specparamlimits_integrity_fail = specparamlimits_integrity_fail.append(specparamlimits_table.iloc[i:i+1])
            except:
                logger.error("Other", exc_info  = True)
                specparamlimits_parent_key_fail = specparamlimits_parent_key_fail.append(specparamlimits_table.iloc[i:i+1])
        conn.close()
        help.excel(specparamlimits_integrity_fail, 'specparamlimits_integrity_fail')
        help.excel(specparamlimits_parent_key_fail, 'specparamlimits_parent_key_fail')