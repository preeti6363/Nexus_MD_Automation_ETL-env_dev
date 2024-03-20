# The purpose of this moodule is to manage the trigger business logic for Use Case 01 - Rewiring of FPPs.

# Scope business_logic folder so it is visible when running from ths module.
import sys
import os
import logging

CURRENT_PATH = os.path.dirname(os.path.realpath(__file__))
PARENT_PATH = os.path.dirname(CURRENT_PATH)
sys.path.append(PARENT_PATH)

# Custom Modules within this application.
from business_logic.services import config as Config
from business_logic import user_interface

class TriggerLogic:
    def __init__(self):
        print('Instantiating the MdmaConfig class...')
        self.mdma_config = Config.MdmaConfig()

    def run_usecase_01(self):
        print('Triggering usecase1...')
        UI = user_interface.SharePoint(mdma_config=self.mdma_config)
        listid = UI.get_listid(UI.listname01)
        # Sync SharePoint picklist fields.
        UI.sync_departments_choices(listid) 
        UI.sync_change_requests_choices(listid)
        # Fetch Records for Processing:
        print('Processing records usecase1...')
        UI.process_records(listid)
        print('Finished processing of usecase1.')

    
    def run_usecase_02(self):
        print('Triggering usecase2...')
        UI = user_interface.SharePoint(mdma_config=self.mdma_config)
        listid = UI.get_listid(UI.listname02)
        print('list id for usecase2: ' + listid)
        # Sync SharePoint picklist fields.
        UI.sync_departments_choices(listid, columnid='sourcesite') 
        UI.sync_departments_choices(listid, columnid='targetsite') 
        UI.sync_change_requests_choices(listid)
         # Fetch Records for Processing:
        print('Processing records usecase2...')
        UI.process_records_2(listid)
        print('Finished processing of usecase2.')

    def remove_certificates(self):
        print('Removing certificate...')
        if self.mdma_config.enovia_cert_path: os.remove(self.mdma_config.enovia_cert_path) 
        if self.mdma_config.nexus_cert_path: os.remove(self.mdma_config.nexus_cert_path)
        print('Certs removed.')

if __name__ == '__main__':
    TL = TriggerLogic()
    TL.run_usecase_01()
    TL.run_usecase_02()
    TL.remove_certificates()


