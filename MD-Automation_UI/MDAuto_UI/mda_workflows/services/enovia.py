import json
from requests.auth import HTTPBasicAuth
import xmltodict
import os
import pandas as pd
import sys
from bs4 import BeautifulSoup

# sys.path.append('app/services')
CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)
from utils.make_api_request import make_api_request

class Enovia:
    def __init__(self, mdma_config):
        # Pass in an instance of the MdmaConfig class.  
        # NOTE:If it is not passed it, it will instantiate an instance of the config class which may slow down the application as this operation takes a few seconds.
        self.__config = mdma_config

        # Fetch Credentials
        self.username = self.__config.enovia_username
        self.password = self.__config.enovia_password
        self.tn = self.__config.enovia_usertn
        self.sysusername = self.__config.enovia_sysname
        self.syspassword = self.__config.enovia_syspass
        self.url = self.__config.enovia_url 
        self.headers = {'content-type':'application/soap+xml','charset': 'UTF-8','action':'/pisces/plm/invokedatahandler'}

    def fetch_material_data(self, name, revision='', save_json = False):
        body = """
            <soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope" xmlns:req="http://www.pg.com/esb/request">
            <soap:Header/>
            <soap:Body>
                <req:PLMDataHandlerRequest>
                    <req:Action>Request</req:Action>
                    <req:Service>
                        <req:Name>extractData</req:Name>
                        <req:Parameters>
                        <req:UserName>{sysusername}</req:UserName>
                        <req:UserPass>{syspassword}</req:UserPass>
                        <req:SystemName>SOAPUI</req:SystemName>
                        <req:ConfigurationPacketName>Material</req:ConfigurationPacketName>
                        <req:DataTarget>Enovia</req:DataTarget>
                        <req:Enovia>
                            <req:ApplicationUser>{username}</req:ApplicationUser>
                            <req:ApplicationUserPass>{password}</req:ApplicationUserPass>
                            <req:Type>Material</req:Type>
                            <req:Name>{name}</req:Name>
                            <req:Revision>{revision}</req:Revision>
                        </req:Enovia>
                        </req:Parameters>
                    </req:Service>
                </req:PLMDataHandlerRequest>
            </soap:Body>
            </soap:Envelope>        
        """.format(
            sysusername = self.sysusername, 
            syspassword = self.syspassword, 
            username = self.username, 
            password = self.password, 
            name = name,
            revision = revision
        )
        r = self.query(body)
        
        if save_json:
            data = self.parse_xml_to_dict(r.text)
            self.save_json_to_file_pretty(data)

        print(body)
        return r.text

    
    def get_mepsepcode(self, mep):
        if mep.ManufacturerCode:
            return mep.ManufacturerCode.string
        elif mep.SupplierCode:
            return mep.SupplierCode.string
        else:
            print('No Supplier and no Manufacturer ID!')
            return
        
    def fetch_sites_suppliers(self, name, revision):
        """
        This method is used to retrieve Manufacturer (meps) or Supplier (seps) ids + plant code (pln:Code) 
        where pln:Authorized is *Yes* or *True* and meps/seps state is *Release*, using productid and revision.
        """
        # Fetch Material Data
        xml = self.fetch_material_data(name, revision, save_json=True)
        # Parse Data 
        soup = BeautifulSoup(xml, 'xml')
        suppliers_manufacturers_tags = ['pln:Manufacturer', 'pln:Supplier']
        meps = soup.find_all(suppliers_manufacturers_tags)
        filtered_meps = {mep for mep in meps if mep.State and mep.State.string == 'Release'}
        sites = set()
        # Filter Data
        for mep in filtered_meps:
            for plant in mep.find_all('pln:Plant'):
                if plant.Authorized and plant.Authorized.string.lower() in ['yes', 'true']:
                    sites.add((
                            plant.Code.string,
                            self.get_mepsepcode(mep)
                        ))
        # Transform Data
        df_data = [{'site': site, 'supplier': mep} for site, mep in sites]
        df = pd.DataFrame(df_data)
        print(df)
        return df
    
    def drilldown_mep(self, mep, site):
        '''
        This method executes a list of checks and returns mep id if it passes 
        all of them.
        Parameters:
            mep (bs4.element.Tag):  Manufacturer under test.
            site (str):             Plant Code.
        '''
        # 1. Check if mep is in 'Release' state.
        if mep.State.string == 'Release':
            for pqr in mep.find_all('pln:PQR'):
                # 2. Check if PQR is 'Approved'.
                if pqr.State.string == 'Approved':
                    for plant in pqr.find_all('pln:Plant'):
                        # 3. Check is plant is authorized and on site.
                        if plant.Code and plant.Authorized and \
                            pqr.State and plant.Code.string == site and \
                            plant.Authorized.string.lower() in ['yes', 'true']:
                            # 4. Get mep or sep code.
                            return self.get_mepsepcode(mep)
                    
    def fetch_suppliers_for_site(self, name, revision, site, file=None):
        # Parses the material data to only return valid supplier information for a given site.
        # NOTE: MEP and/or SEP must be in Release
        # NOTE: PQR must be approved.
        # NOTE: Logic aboce moved to drilldown_mep(self, mep, site):
        
        # Fetch Material Data
        xml = file if file else self.fetch_material_data(name, revision)
        soup = BeautifulSoup(xml, 'xml')
        suppliers_manufacturers_tags = ['pln:Manufacturer', 'pln:Supplier']
        meps = soup.find_all(suppliers_manufacturers_tags)
        suppliers = set()
        for mep in meps:
            mep_id = self.drilldown_mep(mep, site)
            if mep_id: 
                suppliers.add(mep_id)
        sorted_suppliers = sorted(list(suppliers))
        print('SUPPLIERS: ', sorted_suppliers)
        return sorted_suppliers

    def query(self, body):  
        print(f'Querying Enovia...\n{self.url}')
        response = make_api_request(
            url=self.url,
            method='POST',
            max_retries=4, 
            retry_delay=2,
            headers=self.headers, 
            data=body, 
            verify=self.__config.enovia_cert_path or (CURRENT_PATH + '/sandenovia.pem'), 
            auth=HTTPBasicAuth(self.tn, self.password)
        )
        print(f'Request to {self.url} was successfull!')
        return response

    def parse_xml_to_dict(self, xmlstring):
        xmlstring = str(xmlstring).strip()
        data_dict = xmltodict.parse(xmlstring)
        json_data = json.dumps(data_dict)
        data = json.loads(json_data)
        return data
    
    def save_json_to_file_pretty(self, dictdata):
        path = 'app/services/temp/'
        
        if not os.path.exists(path):
            os.makedirs(path)

        with open(f'{path}temp.json', 'w') as fp:
            json.dump(dictdata, fp, indent=4)

if __name__ == '__main__':

    import config

    mdma_config = config.MdmaConfig()
    E = Enovia(mdma_config=mdma_config)
    # E.fetch_material_data('10000001', save_json=True) # Water - No MEPs
    # E.fetch_material_data('95672996', save_json=True) # MEP MEP-00061076
    # Sample Materials from Felipe
    # E.fetch_material_data('91489039', save_json=True) # Raw Material; 004; No Plants authorzied to use, odd plants; MEPs & SEPs
    # E.fetch_material_data('91417172', save_json=True) # Packaging Material Part; 002; One Plant; 1 MEP in Release
    # E.fetch_material_data('91765609', save_json=True) # No records in SIT.

    # info1 = E.fetch_material_data('10071406', save_json=True) # Raw Material; 008; 1 MEP; Many Plants Authorized to Use
    # print(info1)
    # info2 = E.fetch_sites_suppliers('13045251', '012') 
    # print(info2)
    # info2 = E.fetch_sites_suppliers('10090615', '008') 
    # print(info2)
    sites = E.fetch_suppliers_for_site('10090615', '008', '2667')
    print(sites)
    # sites = E.fetch_suppliers_for_site('13045251', '012', '4811')
    # print(sites)
    