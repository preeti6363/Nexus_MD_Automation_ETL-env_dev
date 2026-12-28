from datetime import date
import threading
import warnings
import os
import sys
import logging

# sys.path.append('app/services')
# CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
# PARENT_PATH = os.path.dirname(CURRENT_PATH)
# sys.path.append(PARENT_PATH)

try:
    from .config import MdmaConfig
    from mda_workflows.utils.make_api_request import make_api_request
    from mda_workflows.utils.db_utils import get_engine, query_str_to_df
except ImportError:
    from .config import MdmaConfig
    from utils.make_api_request import make_api_request
    from utils.db_utils import get_engine, query_str_to_df

class Services:
    # Engine cache: one SQLAlchemy engine per unique set of DB connection params.
    # Engines are thread-safe and designed to be created once (they manage a connection pool internally).
    _engine_cache: dict = {}
    _engine_lock = threading.Lock()

    def __init__(self, mdma_config=None):
        # Instantiate with an instance of the mdma_config class.
        print("Initiating the LabVantage Services Class")

        # Get's today's date and formats in so it is ready to load into LabVantage.
        self.today_str = date.today().strftime("%d-%b-%Y")
        # print('Today is', self.today_str)
        self.mdma_config = mdma_config
        # Create Token Based Authentication Variables.
        token = mdma_config.labvantage_rest_token
        self.token_username = 'MDMA_Integration'
        self.base_url = 'https://{environment}/labvantage/rest/'.format(environment=mdma_config.environment)
        self.addsdi_url = self.base_url + 'actions/AddSDI'
        self.editsdi_url = self.base_url + 'actions/EditSDI'
        self.setsdiversionstatustocurrent_url = self.base_url + 'actions/SetSDIVersionStatusToCurrent'

        self.headers = {'authorization':'Token {token}'.format(token=token)}

        # Solar Lint Clean Up:
        self.where = 'WHERE rownum < 10000'

        # Suppresing warnings.  To clean up outputs.  Main warning is to use SQL Alchemy for pd.read_sql.
        warnings.filterwarnings('ignore')

        # NOTE: This value should be set to True.  If it fails, then fix the certificate issue.
        # self.verify = mdma_config.nexus_cert_path or './dev.cert'
        self.verify = False
        self.environment = mdma_config.environment

        # SQLAlchemy Engine — reuse a cached engine for the same DB connection params.
        # Uses double-checked locking (same pattern as MdmaConfig.get_instance).
        _cache_key = (
            mdma_config.labvantage_database_username,
            mdma_config.labvantage_database_server,
            mdma_config.labvantage_database_port,
            mdma_config.labvantage_database_sid,
            mdma_config.labvantage_database_service_name,
        )
        if _cache_key not in Services._engine_cache:
            with Services._engine_lock:
                if _cache_key not in Services._engine_cache:
                    Services._engine_cache[_cache_key] = get_engine(
                        username=mdma_config.labvantage_database_username,
                        password=mdma_config.labvantage_database_password,
                        server=mdma_config.labvantage_database_server,
                        port=mdma_config.labvantage_database_port,
                        sid=mdma_config.labvantage_database_sid,
                        service_name=mdma_config.labvantage_database_service_name,
                    )
        self.conn = Services._engine_cache[_cache_key]
    # ADDRESSES

    def get_addresses(self, addressid):
        sql = f"SELECT * FROM LV_SENSORY_PROD.ADDRESS WHERE ADDRESSID = '{addressid}'"
        df = self.query_oracle_to_df(sql)

        return df       

    # CATEGORIES

    def get_category(self, categoryid=False, categorydesc=False, sdcid=False):    
        print('Quering Category Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.CATEGORY " + where
        df = self.query_oracle_to_df(sql)

        return df       

    def create_categories_if_not_existing(self, categoryid, sdcids, changerequestid, departmentid):
        print('EVALUATING CATEGORY Records...', categoryid, sdcids)
        
        # Query Oracle to see what 
        df = self.get_category(categoryid=categoryid)

        # Create a list of new SDCIDS that need to be created for the category.
        if df.shape[0] == 0:
            new_sdcids = sdcids
        else:
            current_sdcids = df['sdcid'].to_list()
            new_sdcids = list(set(sdcids) - set(current_sdcids))

        # Create Category Records
        print('*** CREATING CATEGORY Records...', categoryid, new_sdcids)
        for new_sdcid in new_sdcids:
            response = self.create_category(categoryid, new_sdcid)
            if not response.ok:
                print(response.json())
                logging.critical(f'UNABLE TO CREATE CATEGORY: {response.json()}')
            
            # Update Change Log with Change Request Information
            response = self.checkout_changelog(sdcid='Category', keyid1=categoryid, keyid2=new_sdcid, departmentid=departmentid, changerequestid=changerequestid)
            changelogid = response.json()['output']['changelogid']
            
            self.edit_changelog(keyid1=changelogid, changerequestid=changerequestid, securitydepartment=departmentid)

            self.checkin_changelog(changelogid)

    def create_category(self, categoryid, sdcid):
        print('*** CREATING NEW CATEGORY...', categoryid, sdcid)
        url = self.addsdi_url
        body = {
            "sdcid": "Category",
            "categoryid": categoryid,
            "keyid2": sdcid,
            "checkinsdiflag": 'Y',
        }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    # CATEGORYITEMS

    def get_categoryitem(self, categoryid=False, sdcid=False, keyid1=False):    
        print('Quering Category Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.CATEGORYITEM " + where
        df = self.query_oracle_to_df(sql)

        return df       

    def create_categoryitem(self, categoryid, sdcid, keyid1):
        print('*** CREATING NEW CATEGORYITEM...', categoryid, sdcid, keyid1)
        url = self.base_url + 'actions'

        # Examples:
        # sdcid: LV_samplingPlan
        # keyid1: samplingplanid

        field_dictionary = {"sdcid": sdcid,
                "linkid": 'category items',
                "keyid1": keyid1, 
                "categoryid": categoryid,
            }

        body = {'actionblock':
            [
                {'action': 
                    {
                        'id':'AddCategoryItem',  # This is the action block id that I'm seeing in the MD_Automation code.
                        'name':'action',
                        'property': field_dictionary
                    }
                }
            ]
        }   
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def delete_categoryitems(self, df):
        print('*** DELETING NEW CATEGORYITEM...')
        print(df)

        # Return None if dataframe is empty.
        if df.shape[0] == 0:
            return None

        url = self.base_url + 'actions'

        for index, row in df.iterrows():

            field_dictionary = {
                    "sdcid": str(row['sdcid']),
                    "keyid1": str(row['keyid1']), 
                    "categoryid": str(row['categoryid']),
                }

            body = {'actionblock':
                [
                    {'action': 
                        {
                            'id':'DeleteCategoryItem',  # This is the action block id that I'm seeing in the MD_Automation code.
                            'name':'action',
                            'property': field_dictionary
                        }
                    }
                ]
            }   
            print(body)

            response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)
            
        return response

    # CHANGE REQUESTS

    def get_change_request(self, changerequestid=False, longdescription=False, changerequeststatus=False, securitydepartment=False):
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.CHANGEREQUEST " + where
        df = self.query_oracle_to_df(sql)

        return df       

    def create_change_request(self, longdescription):
        # Create one change request for collection of object that we want to group.
        
        url = self.addsdi_url  

        body = {"sdcid": "LV_ChangeRequest"
                ,"longdescription": longdescription                
                ,"externalreference": self.token_username   # Category Tag.  Free Text Up to 2000 Char.
                ,"changerequeststatus": 'Accepted'
                ,'assigneduserid': self.token_username      # Integration account user.
            }

        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                            headers=self.headers, verify=self.verify)

        newkeyid1 = response.json()['output']['newkeyid1']
        return newkeyid1

    # CHANGE LOGS

    def get_change_log(self, changelogid=False, changerequestid=False, linksdcid=False, linkkeyid1=False, linkkeyid2=False):
        print('Quering Change Log Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.CHANGELOG " + where
        df = self.query_oracle_to_df(sql)

        return df       

    def create_change_log(self, sdcid, keyid1, keyid2, changerequestid, departmentid, keyid3=''):
        print('*** CREATING CHANGE LOG',sdcid, keyid1, keyid2, changerequestid, departmentid, keyid3)
        url = self.base_url + 'actions'  

        # NOTE: Sucessfully creates, but cannot find the record via the UI.  Not sure what is happening.
        # NOTE: Does not return the Change Log Number.
        # NOTE: sdcids:
        # - Product = Product
        # - Sampling Plan = LV_SamplingPlan

        field_dictionary = {"sdcid": sdcid 
                ,"keyid1": keyid1  # object id.  e.g. SamplingPlan id.                    
                ,"keyid2": int(keyid2)  # objectversionid.  NOTE: As Numeric
                ,"keyid3": keyid3 # Only needed for Paramlists, other wise leave blank.     
                ,"changerequestid": changerequestid  # get from change request method.
                ,"departmentid": departmentid  
            }

        body = {'actionblock':
            [
                {'action': 
                    {
                        'id':'CheckOutSDI',
                        'name':'action',
                        'property': field_dictionary
                    }
                }
            ]
        }   
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                            headers=self.headers, verify=self.verify)


    def edit_changelog(self, keyid1='', changerequestid='', securitydepartment=''):
        print('*** EDITING CHANGE LOG')
        # NOTE: keyid1 is the changelogid
        # NOTE: If left blank, it will not be added to the body.

        # Forms all input attributes into a dictionary of key value pairs, except for those which have a value of False
        body = {key:val for key, val in locals().items() if key != 'self' and val != ''}
        body['sdcid'] = 'LV_ChangeLog'

        # Example Body:
        # body = {
        #     "keyid1": keyid1,
        #     "changerequestid": changerequestid,
        #     "sdcid": "LV_ChangeLog",
        # }

        print(body)

        url = self.base_url + 'actions/EditSDI'
        # response = requests.post(url = url, json = body, headers = self.headers, verify=self.verify)
        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)
        return response

    def checkin_changelog(self, changelogid):
        print('*** CHECKING IN CHANGE LOG')
        url = self.base_url + 'actions'  

        field_dictionary = {
                "sdcid": 'LV_ChangeLog',
                "changelogid": changelogid,          
            }

        body = {'actionblock':
            [
                {'action': 
                    {
                        'id':'CheckInSDI',
                        'name':'action',
                        'property': field_dictionary
                    }
                }
            ]
        }   
        print(body)

        # response = requests.post(url = url, json = body, headers = self.headers, verify=self.verify)
        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def checkout_changelog(self, sdcid='', keyid1='', keyid2='', keyid3='', departmentid='MBC', changerequestid=''):
        print('*** CHECKING OUT CHANGE LOG')
        # sdcid: Product; keyid1 & keyid2 REQUIRED
        # sdcid: LV_ProdVariant; keyid1 REQUIRED

        url = self.base_url + 'actions/CheckOutSDI'  

        body = {
                "sdcid": sdcid,
                "keyid1": str(keyid1),
                "keyid2": str(keyid2),
                "keyid3": str(keyid3),
                "changerequestid": changerequestid,
                "departmentid": departmentid,
            }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)
        return response

    # DEPARTMENTS
    
    def get_department_list(self):
        print('Quering Departments...')
        # Gets all the attributes and assigns them to a dictionary.

        # NOTE: I have been told that the devgroupflag controls if a site can promote from MDPS to PROD.
        sql = "SELECT DEPARTMENTID FROM LV_SENSORY_PROD.DEPARTMENT WHERE ACTIVEFLAG = 'Y' AND DEVGROUPFLAG = 'Y'"
        df = self.query_oracle_to_df(sql)
        departments = df['departmentid'].to_list()

        return departments      

    # PROCESS GROUP METHODS

    def get_processgroupitems(self, u_processgroupid=False, u_processgroupversionid=False, u_processgroupitemid=False,itemsdcid=False, itemkeyid1=False, secsdcid=False):
        print('Quering PROCESSGROUPITEM Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.u_processgroupitem " + where
        df = self.query_oracle_to_df(sql)

        return df       

    def create_processgroupitems(self, df):
        print('\n*** CREATING NEW PROCESS GROUP ITEMS...')
        print(df)

        url = self.base_url + 'actions'

        for index, row in df.iterrows():

            field_dictionary = {
                    "sdcid": "ProcessGroup",
                    'keyid1': row['u_processgroupid'],
                    'keyid2': row['u_processgroupversionid'],
                    'linkid': 'u_processgroupitem_link',
                    'itemsdcid': 'LV_ProdVariant',
                    'itemkeyid1': row['itemkeyid1'],
                    'secsdcid': 'LV_SamplingPlan',
                    'seckeyid1': row['seckeyid1'],
                    "checkinsdiflag": 'Y',
                }

            body = {'actionblock':
                [
                    {'action': 
                        {
                            'id':'AddSDIDetail',
                            'name':'action',
                            'property': field_dictionary
                        }
                    }
                ]
            }   
            print(body)

            response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    # PRODUCT METHODS

    def create_products(self, df, referencekey=False):
        print('*** CREATING NEW PRODUCT...')
        print(df)
        url = self.addsdi_url

        for index, row in df.iterrows():

            # CREATE PRODUCT IN CHECKED OUT STATUS.

            body = {"sdcid": "Product", # to fail: Product1
                "s_productversionid": int(row['s_productversionid']),
                "productclassification": row['productclassification'],
                "productdesc": row['productdesc'],
                "productmodeflag": row['productmodeflag'],
                "s_productid": row['s_productid'],
                "sampletypeid": row['sampletypeid'],
                "u_revisionnumber": row['u_revisionnumber'],
                "checkinsdiflag": "Y",
            }

            if referencekey:
                body["u_referencekey"] = row['s_productid']

            print(body)

            response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def get_products(self, s_productid=False, s_productversionid=False, u_revisionnumber=False, versionstatus=False):
        print('Quering Product Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = 'WHERE rownum < 10'
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"
        
        # For SQL statement for directly database query.
        sql = "SELECT * FROM LV_SENSORY_PROD.S_PRODUCT " + where
        df = self.query_oracle_to_df(sql)

        return df

    def set_product_version_to_current(self, s_productid=False, s_productversionid=False):
        # NOTE: Record must be checked out for this to appear in the Snap Shot!!
        print('*** UPVERSION PRODUCT VERSIONSTATUS...')
        
        url = self.base_url + 'actions'

        field_dictionary = {
                "sdcid": "Product",                      
                "keyid1": s_productid,
                "keyid2": int(s_productversionid),
                "versionstatus": "C",
            }

        body = {'actionblock':
            [
                {'action': 
                    {
                        'id':'SetSDIVersionStatusToCurrent', # to change
                        'name':'action',
                        'property': field_dictionary
                    }
                }
            ]
        }   

        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    # PRODUCT VARIANT METHODS

    def create_product_variant(self, df, checkinsdiflag='N'):
       
        print('*** CREATING PRODUCT VARIANT...')
        print(df)
        url = self.addsdi_url

        for index, row in df.iterrows():
            body = {
                    "sdcid": "LV_ProdVariant",   #                   
                    "currentstateid": row['currentstateid'],
                    "productionsiteaddressid": row['productionsiteaddressid'],
                    "productionsiteaddresstype": row['productionsiteaddresstype'],
                    "prodvariantdesc": row['prodvariantdesc'],
                    "prodvarianttype": row['prodvarianttype'],
                    "prodvariantruleid": row['prodvariantruleid'],
                    "samplingplanid": row['samplingplanid'],      
                    "productid": row['productid'],
                    "productversionid": row['productversionid'],
                    "u_autoreleaseflag": row['u_autoreleaseflag'] or '',
                    "u_distributionregion": row['u_distributionregion'] or '',
                    "u_typeofwork": row.get('u_typeofwork') ,
                    "u_provisionalflag": "Y",
                    "checkinsdiflag": checkinsdiflag,         
                }
            auto_print_label = row.get('u_autoprintlabelflag')
            if auto_print_label is not None:
                normalized_auto_print_label = str(auto_print_label).strip().upper()
                if normalized_auto_print_label not in ('', 'NAN', 'NONE'):
                    body["u_autoprintlabelflag"] = normalized_auto_print_label
            print(body)

            response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def create_product_variant_v2(self,currentstateid,productionsiteaddressid,productionsiteaddresstype,prodvariantdesc,prodvarianttype,prodvariantruleid,samplingplanid,supplieraddressid,productid,productversionid,u_autoreleaseflag,u_typeofwork,checkinsdiflag=
    'N', u_autoprintlabelflag=None):
        print('*** CREATING PRODUCT VARIANT V2...')
        url = self.addsdi_url

        body = {
            "sdcid": "LV_ProdVariant",                      
            "currentstateid": currentstateid,
            "productionsiteaddressid": productionsiteaddressid,
            "productionsiteaddresstype": productionsiteaddresstype,
            "prodvariantdesc": prodvariantdesc,
            "prodvarianttype": prodvarianttype,
            "prodvariantruleid": prodvariantruleid,
            "productid": productid,
            "productversionid": productversionid,
            "samplingplanid": samplingplanid,      
            "supplieraddressid": supplieraddressid,
            "u_autoreleaseflag": u_autoreleaseflag or '',       
            "u_typeofwork": u_typeofwork,
            "u_provisionalflag": "Y",
            "checkinsdiflag": checkinsdiflag,         
        }

        if u_autoprintlabelflag is not None:
            body["u_autoprintlabelflag"] = u_autoprintlabelflag

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def get_product_variants(self, productid=False, productversionid = False, samplingplanid=False, productionsiteaddressid=False):
        print('Quering Product Variant Records...')
        # Gets all the attributes and assigns them to a dictionary.
        attributes = locals()

        # Itterate through method arguments to form where clause. NOTE: If false, it is ignored.
        where = self.where
        for key, value in attributes.items():
            if key != 'self' and value:
                where += " AND " + str(key) + " = '" + str(value) + "'"

        sql = "SELECT * FROM LV_SENSORY_PROD.S_PRODVARIANT " + where
        df = self.query_oracle_to_df(sql)

        return df

    def copy_product_variant(self, old_prodvariantid,new_prodvariantdesc='', new_productid='', new_productversionid='', u_autoprintlabelflag=None):
       
        print('*** COPYING PRODUCT VARIANT...')
        
        url = self.addsdi_url  

        body = {
                "sdcid": 'LV_ProdVariant',
                "prodvariantdesc": new_prodvariantdesc, # NEW PV DESC
                "templatekeyid1": old_prodvariantid, # OLD PV ID
                "copysdi": 'Y',
                "checkinsdiflag": 'Y',
                "productid": new_productid, # NEW PV DESC
                "productversionid": new_productversionid, # NEW PV DESC
                "u_provisionalflag": "Y",
            }
        if u_autoprintlabelflag is not None:
            body["u_autoprintlabelflag"] = u_autoprintlabelflag

        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    # SAMPLING PLAN METHODS
    def add_sampling_plan_detail_spec(self, s_samplingplanid, s_samplingplanversionid, s_samplingplanitemno, specid, specversionid, checkinsdiflag = 'Y'):
        print('*** ADDING SAMPLING PLAN SPEC...')

        url = f'{self.base_url}actions/AddSDIDetail'

        body = {
            "sdcid": "LV_SamplingPlan",
            'keyid1': s_samplingplanid,
            'keyid2': str(s_samplingplanversionid),
            's_samplingplanitemno': str(s_samplingplanitemno),
            'linkid': 'item',
            'itemsdcid': 'SpecSDC',
            'itemkeyid1': specid,
            'itemkeyid2': specversionid,
            "checkinsdiflag": checkinsdiflag,
        }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def get_sampling_plans(self, s_samplingplanid=False, versionstatus=False):
        print('Quering Sampling Plan Records...')
        sql = "SELECT * FROM LV_SENSORY_PROD.S_SAMPLINGPLAN " \
        f"{self.where} " \
        f"AND s_samplingplanid = '{s_samplingplanid}' " \
        f"AND versionstatus in ({versionstatus}) "
        df = self.query_oracle_to_df(sql)

        return df       

    def get_sampling_plan_specs(self, s_samplingplanid, s_samplingplanversionid):
        print('Quering Sampling Plan Specs...')
        # Gets all the attributes and assigns them to a dictionary.

        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spitem
            WHERE s_samplingplanid = '{s_samplingplanid}'
                AND s_samplingplanversionid = '{s_samplingplanversionid}'
                AND itemsdcid = 'SpecSDC'
        """
        df = self.query_oracle_to_df(sql)
        return df       

    def get_sampling_plan_spec_details(self, s_samplingplanid, s_samplingplanversionid, specid):
        print('Quering Sampling Plan Spec Datail Numbers...')
        # Gets all the attributes and assigns them to a dictionary.

        sql = f"""
            SELECT spd.*
            FROM lv_sensory_prod.s_spitem spi
            JOIN lv_sensory_prod.s_spdetailitem spd 
                ON spi.s_samplingplanid = spd.s_samplingplanid 
                AND spi.s_samplingplanversionid = spd.s_samplingplanversionid
                AND spi.s_samplingplanitemno = spd.s_samplingplanitemno
            WHERE spi.s_samplingplanid = '{s_samplingplanid}'
                AND spi.s_samplingplanversionid = '{s_samplingplanversionid}'
                AND spi.itemsdcid = 'SpecSDC'
                AND itemkeyid1 = '{specid}'
            ORDER BY spd.s_samplingplandetailno
        """
        df = self.query_oracle_to_df(sql)
        return df       

    def copy_sampling_plan(self, old_sampling_plan_id,old_sampling_plan_version_id,new_sampling_plan_id, versionstatus='P', keyid2='1'):
       
        print('*** COPYING SAMPLING PLAN...')
        old_sampling_plan_version_id = str(old_sampling_plan_version_id) if old_sampling_plan_version_id else '1'
        
        url = self.addsdi_url  

        field_dictionary = {
                "sdcid": 'LV_SamplingPlan',
                "keyid1": new_sampling_plan_id,
                "keyid2": keyid2,
                "templatekeyid1": old_sampling_plan_id,
                "templatekeyid2": old_sampling_plan_version_id,
                "copysdi": 'Y',
                "checkinsdiflag": 'Y',  # NOTE: For tracability always copy checked in, then check out to department to make any modifications.
                'samplingplandesc': new_sampling_plan_id,
                'versionstatus': versionstatus,
            }

        body = field_dictionary
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def copy_sampling_plan_use_case_02(self, old_sampling_plan_id,old_sampling_plan_version_id,new_sampling_plan_id, security_department, description, versionstatus='P', keyid2='1'):
       
        print('*** COPYING SAMPLING PLAN...')
        old_sampling_plan_version_id = str(old_sampling_plan_version_id) if old_sampling_plan_version_id else '1'
        
        url = self.addsdi_url  

        body = {
                "sdcid": 'LV_SamplingPlan',
                "keyid1": new_sampling_plan_id,
                "keyid2": keyid2,
                "templatekeyid1": old_sampling_plan_id,
                "templatekeyid2": old_sampling_plan_version_id,
                "copysdi": 'Y',
                "checkinsdiflag": 'Y',  # NOTE: For tracability always copy checked in, then check out to department to make any modifications.
                'samplingplandesc': description,
                'versionstatus': versionstatus,
                'securitydepartment': security_department,
            }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def delete_sampling_plan_detail_spec(self, s_samplingplanid, s_samplingplanversionid, s_samplingplanitemno):
        print('*** DELETEING SAMPLING PLAN DETAIL - SPEC...')
        url = f'{self.base_url}actions/DeleteSDIDetail'

        body = {
            "sdcid": 'LV_SamplingPlan',
            "keyid1": str(s_samplingplanid),
            "keyid2": str(s_samplingplanversionid),
            "s_samplingplanitemno": str(s_samplingplanitemno),
            "linkid": 'item',
            "separator": ';',
            "applylock": 'N',
        }
        print(body)
        # support@labvantage.com
        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def set_sampling_plan_detail_spec_checkbox(self, s_samplingplanid, s_samplingplanversionid, specid, s_samplingplandetailnos_list):
        print('*** SET SAMPLING PLAN SPEC DETAIL...')
        url = f'{self.base_url}actions/AddSDIDetail'

        # Get Sampling Plan Item Number
        sql = f"""
            SELECT *
            FROM lv_sensory_prod.s_spitem spd
            WHERE spd.s_samplingplanid = '{s_samplingplanid}'
                AND spd.s_samplingplanversionid = '{s_samplingplanversionid}'
                AND itemkeyid1 = '{specid}'
            """
        df = self.query_oracle_to_df(sql)
        s_samplingplanitemno = df.iloc[0]['s_samplingplanitemno']

        print('SAMPLING PLAN SPEC DETAIL NOs:',type(s_samplingplandetailnos_list),s_samplingplandetailnos_list)
        s_samplingplandetailnos_string = ';'.join(map(str, s_samplingplandetailnos_list))

        body = {
            "sdcid": "LV_SamplingPlan",
            'keyid1': s_samplingplanid,
            'keyid2': str(s_samplingplanversionid),
            's_samplingplanitemno': str(s_samplingplanitemno),
            's_samplingplandetailno': s_samplingplandetailnos_string,
            'usersequence': '1',
            'linkid': 'item',
            'detaillinkid': 'detail',
            'itemsdcid': 'SpecSDC',
            'itemkeyid1': specid,
            'checkinsdiflag': 'Y',
        }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response

    def set_sampling_plan_detail_spec_to_top(self, s_samplingplanid, s_samplingplanversionid, s_samplingplanitemno, specid, usersequence='1'):
        print('*** SET SAMPLING PLAN SPEC DETAIL SPEC TO TOP...')
        url = f'{self.base_url}actions/EditSDIDetail'
        
        body = {
            "sdcid": "LV_SamplingPlan",
            'keyid1': s_samplingplanid,
            'keyid2': str(s_samplingplanversionid),
            's_samplingplanitemno': str(s_samplingplanitemno),
            'usersequence': str(usersequence),
            'linkid': 'item',
            'itemsdcid': 'SpecSDC',
            'itemkeyid1': specid,
        }
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)
        
        return response

    def set_sampling_plan_version_to_current(self, s_samplingplanid=False, s_samplingplanversionid=False):
        # NOTE: Record must be checked out for this to appear in the Snap Shot!!
        print('*** UPVERSION SAMPLING PLAN VERSIONSTATUS...')
        
        url = self.setsdiversionstatustocurrent_url

        body = {
                "sdcid": "LV_SamplingPlan",                      
                "keyid1": s_samplingplanid,
                "keyid2": int(s_samplingplanversionid),
                "versionstatus": "C",
            }

        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)

        return response
       
    # SPEC METHODS
    def copy_spec(self, old_specid, old_specversionid, new_specid, new_securitydepartment, versionstatus='P', keyid2='1'):
       
        print('*** COPYING SPEC...')
        old_specversionid = str(old_specversionid)
        
        url = self.addsdi_url  

        field_dictionary = {
                "sdcid": 'SpecSDC',
                "keyid1": new_specid,
                "keyid2": keyid2,
                "templatekeyid1": old_specid,
                "templatekeyid2": str(old_specversionid),
                "copysdi": 'Y',
                "checkinsdiflag": 'Y',  # NOTE: For tracability always copy checked in, then check out to department to make any modifications.
                'versionstatus': versionstatus,
                'securitydepartment': new_securitydepartment,
            }

        body = field_dictionary
        print(body)

        response = make_api_request(url=url, method='post', json=body, 
                                    headers=self.headers, verify=self.verify)
        print(url)

        return response

    def set_spec_version_to_current(self, specid=False, specversionid=False):
        # NOTE: Record must be checked out for this to appear in the Snap Shot!!
        print('*** UPVERSION SPEC VERSIONSTATUS...')
        
        url = self.setsdiversionstatustocurrent_url 

        body = {
                "sdcid": "SpecSDC",                      
                "keyid1": specid,
                "keyid2": int(specversionid),
                "versionstatus": "C",
            }

        print(body)

        response = make_api_request(url=url, method='post', json=body, headers=self.headers, 
                                    verify=self.verify)

        return response
    
    def set_spec_version_status(self, specid=False, specversionid=False, versionstatus='C'):
        # NOTE: Record must be checked out for this to appear in the Snap Shot!!
        print('*** UPVERSION SPEC VERSIONSTATUS...')
        
        url = self.base_url + 'actions/SetSDIVersionStatus'

        body = {
                "sdcid": "SpecSDC",                      
                "keyid1": specid,
                "keyid2": int(specversionid),
                "versionstatus": versionstatus,
            }

        print(body)

        response = make_api_request(url=url, method='post', json=body, headers=self.headers, 
                                    verify=self.verify)

        return response

    def set_product_version_status(self, productid=False, specversionid=False, versionstatus='C'):
        print(f'*** SETTING UP PRODUCT VERSIONSTATUS TO {versionstatus}...')
        
        url = self.base_url + 'actions/SetSDIVersionStatus'

        body = {
                "sdcid": "Product",                      
                "keyid1": productid,
                "keyid2": int(specversionid),
                "versionstatus": versionstatus,
            }

        print(body)

        response = make_api_request(url=url, method='post', json=body, headers=self.headers, 
                                    verify=self.verify)

        return response


    # SERVER CONNECTIVITY METHODS
    def query_oracle_to_df(self, sql):
        return query_str_to_df(sql=sql, engine=self.conn)

    def rest_policy_connectivity_rest_test(self):
        # Developed per Defect 5963 MDPS Issue.
        print('*** REST POLICY CONNECTIVITY TEST...')
        url = self.base_url
        print(url)

        response = make_api_request(url=url, method='get', headers=self.headers, verify=self.verify)

        return response

if __name__ == '__main__':
    mdma_config = MdmaConfig()
    LV = Services(mdma_config=mdma_config)

    LV.rest_policy_connectivity_rest_test()

    # if True:
    #     LV.delete_sampling_plan_detail_spec(s_samplingplanid='10045956_Common_1864', s_samplingplanversionid='1', s_samplingplanitemno='28')
    # else:
    #     LV.add_sampling_plan_detail_spec(s_samplingplanid='10045956_Common_1864', s_samplingplanversionid='1', s_samplingplanitemno='28', specid='10045956_Common_AP_1864', specversionid='C', checkinsdiflag = 'N')
    # LV.set_sampling_plan_detail_spec_to_top()
    # df = LV.get_sampling_plan_spec_details(s_samplingplanid='10071406_Common_2667',s_samplingplanversionid='1',specid='10071406_Common_All_2667')
    # s_samplingplandetailnos = df['s_samplingplandetailno'].tolist()
    # print(s_samplingplandetailnos)
    # LV.set_sampling_plan_detail_spec_checkbox(s_samplingplanid='10071406_Common_4861', s_samplingplanversionid='1', specid='10071406_Common_All_4861', s_samplingplandetailnos_list=s_samplingplandetailnos)

    # LV.conn.close()