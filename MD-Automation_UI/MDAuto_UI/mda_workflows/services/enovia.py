import json
from requests.auth import HTTPBasicAuth
# import xmltodict
import os
import pandas as pd
import sys
from bs4 import BeautifulSoup

# sys.path.append('app/services')
CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)
try:
    from mda_workflows.utils.make_api_request import make_api_request
except ImportError:
    from utils.make_api_request import make_api_request

class Enovia:
    def __init__(self, mdma_config, fpm_token):
        # Pass in an instance of the MdmaConfig class.
        # NOTE:If it is not passed it, it will instantiate an instance of the config class which may slow down the application as this operation takes a few seconds.
        self.__config = mdma_config

        # Fetch Credentials
        self.fpm_url = self.__config.fpm_url
        self.fpm_token = f"Bearer {fpm_token}"

    def fetch_sites_suppliers(self, name, revision):
        """
        This method is used to retrieve Manufacturer (meps) or Supplier (seps) ids + plant code (pln:Code)
        where pln:Authorized is *Yes* or *True* and meps/seps state is *Release*, using productid and revision.
        """
        # Fetch Material Data
        url = self.fpm_url + 'specifications/' + name + ',' + revision + ',' + "Raw Material"
        data = make_api_request(url, headers={"Authorization": self.fpm_token}, verify=False).json()
        suppliers = data["componentEquivalents"]["suppliers"]
        manufacturers = data["componentEquivalents"]["manufacturers"]
        elements = suppliers + manufacturers
        sites = set()
        for element in elements:
            if element["state"] == "Release":
                for pqr in element["pqRs"]:
                    for plant in pqr['plants']:
                        if plant['authorized'].lower() in ['yes', 'true']:
                            sites.add((plant['code'], element.get("manufacturerCode", element.get("supplierCode", None))))
        df_data = [{'site': site, 'supplier': mep} for site, mep in sites]
        df = pd.DataFrame(df_data)
        print(df)
        return df

    def fetch_suppliers_for_site(self, name, revision, site, file=None):
        # Parses the material data to only return valid supplier information for a given site.
        # NOTE: MEP and/or SEP must be in Release
        # NOTE: PQR must be approved.
        # NOTE: Logic aboce moved to drilldown_mep(self, mep, site):

        # Fetch Material Data
        url = self.fpm_url + 'specifications/' + name + ',' + revision + ',' + "Raw Material"
        data = make_api_request(url, headers={"Authorization": self.fpm_token}, verify=False).json()
        suppliers = data["componentEquivalents"]["suppliers"]
        manufacturers = data["componentEquivalents"]["manufacturers"]
        elements = suppliers + manufacturers
        result = []
        for element in elements:
            if element["state"] in ["Release", "Approved"]:
                for pqr in element["pqRs"]:
                    if pqr["state"] == "Approved":
                        for plant in pqr["plants"]:
                            if plant['authorized'].lower() in ['yes', 'true'] and plant['code'] == site:
                                result.append(element.get("manufacturerCode", element.get("supplierCode", None)))
        sorted_suppliers = sorted(list(set(result)))
        print('SUPPLIERS: ', sorted_suppliers)
        return sorted_suppliers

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
