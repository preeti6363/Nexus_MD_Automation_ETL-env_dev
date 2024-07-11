# The purpose of this modules to create a product based off of a HTTP Function App trigger.

import pandas as pd

# Scope business_logic folder so it is visible when running from ths module.
import sys
import os
CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)

# Custom Modules within this application.
from business_logic.services import config as Config
from business_logic.services import labvantage


class CreateStartingRecords():
    def __init__(self):
        print('Instantiating the CreatingStartingRecords class...')
        self.mdma_config = Config.MdmaConfig()
        self.LV = labvantage.Services(self.mdma_config)

    def create_product(self, s_productid, u_revisionnumber, productdesc):
        s_productversionid = 1
        productclassification = 'Finished Product Part'
        sampletypeid = 'Finished'
        versionstatus = 'P'
        checkinsdiflag = "Y"
        productmodeflag = "F"

        cols = [
            's_productid',
            'u_revisionnumber',
            's_productversionid',
            'productdesc',
            'productclassification',            
            'sampletypeid',            
            'versionstatus',            
            'checkinsdiflag',            
            'productmodeflag',            
            ]

        data = [
            s_productid,
            u_revisionnumber,
            s_productversionid,
            productdesc,
            productclassification,            
            sampletypeid,            
            versionstatus,            
            checkinsdiflag,            
            productmodeflag,            
        ]
        
        df = pd.DataFrame([data],columns=cols)
        response = self.LV.create_products(df)
        return response.text
    

if __name__ == '__main__':
    s_productid = 'JF000003'
    u_revisionnumber = '001'
    productdesc = 'CQA TEST MDMA Azure Function'
    CSR = CreateStartingRecords()
    response_text = CSR.create_product(s_productid, u_revisionnumber, productdesc)
    print(response_text)