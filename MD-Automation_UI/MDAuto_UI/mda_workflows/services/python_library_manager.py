# The purpose of this library is to manage installation of python libraries on a local machine (Does not govern hosted environents).
# NOTE: Useful when having to upgrade to a new version of python, or leveraging on a new machine.

import os
import subprocess
import json

class PipManager:
    def __init__(self):
        print('Instantiating PipManager Class...')

        # Additional python packages needed to run MDMA.
        # NOTE: Each of these libraries also need to be added to the 'requirements.txt' file when running the azure function locally and/or deployed.
        self.packages = [
            'pandas',                   # For managing data.
            'requests',                 # For http requests
            'cx_Oracle',                # To connect to the Oracle Database
            'azure-functions',          # To leverage Azure Function App
            'azure-identity',           # To Authenticate into Azure
            'azure-keyvault',           # To Work with Azure Keyu Vault
            'azure-keyvault-secrets',   # To Work with Azure Keyu Vault
            'msal-extensions',          # To Authenticate into Azure
            'xmltodict',                # To convert xml to json
        ]

    def get_package_list(self):
        data = subprocess.check_output(['pip','list','--format','json'])
        packages = json.loads(data)
        print(packages)
        
    def install_upgrade_package(self, package):
        os.system('pip install {package} --upgrade'.format(package=package))

    def install_upgrade_packages(self):
        packages = self.packages
        for package in packages:
            self.install_upgrade_package(package)

if __name__ == '__main__':
    PM = PipManager()
    PM.install_upgrade_packages()
