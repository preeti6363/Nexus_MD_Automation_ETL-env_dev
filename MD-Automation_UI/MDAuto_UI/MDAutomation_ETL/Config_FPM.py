# This is a configuration file for config.py.
# config.py is on .gitignore, allowing you to code in your encrypted credentials, and environment, without impact the repository.
# There are 3 functions that need to be present.  
#   1) def un() which returns a non-encrypted username.
#   2) def pw() which returns a non-encyprted password.
#   3) def env() which will return the environment that you want to run against.  Valid options include, a) 'TEST', 'PROD'.  NOTE: The urls for each of these will be encoded in the class FPM in the fpm.py file.

import getpass
import os

from cryptography.fernet import Fernet
from MDAutomation_ETL.MD_Load_Key import MD_Load_Key

key = MD_Load_Key()


class Config_FPM():
    def __init__(self):
        self.key = key

    # key = MD_Load_Key()
    # ---------------------------------------------------------------------------
    # DESCRIPTION: FPM configuration to fetch environment, username and password. Also encryption of password
    # INPUTS:
    #     Independent methods to encrypt/ decrypt password using local environment variable
    # OUTPUTS:
    #     encrypt/Decrypt password,
    #     username and password
    #     Create encryption Key
    # NOTES: <any caveats to running of this script>
    # REVISION HISTORY
    # Name       Date         Reason    Github Commit
    # Siraz      May-2021     Created   UKN
    # ---------------------------------------------------------------------------
    # Helper method to creates an encryption key, which can then be stored as an Environmental Variable on a Given Machine.
    def create_encryption_key(self):
        key = Fernet.generate_key().decode()
        print('\nNew Key = ' + str(key))
        print('\n')
        return key

    # Helper method to dycrpt passwords.
    def decrypt(self, encrypted_secret, key):
        s = encrypted_secret
        s = s.encode()
        f = Fernet(key)
        s = f.decrypt(s)
        s = s.decode()
        return s

    # Helper method to encrypt passwords
    def encrypt_new_pw(self):
        # This is the environmental varable.  You can name it what you want, but for this example it is 'PythonEncryptionKey'
        key = os.environ.get('PyEncryptionKey') or self.key.get_credential('PyEncryptionKey')
        pw = getpass.getpass(prompt='\nPlease Enter Your Password: ')
        print('Your Password Was:', pw)
        epw = pw.encode()
        f = Fernet(key.encode())
        epw = f.encrypt(epw)
        epw = epw.decode("utf-8")
        print('Your Encrypted Password Is:', epw)
        print('\n')

    # Required method for returing the envrionment you want to run against.
    def env(self):
        print("environment", key.environment)
        if key.environment == 'nx-m.pg.com':
            return 'PROD'
        elif key.environment == 'nx-q.pg.com':
            return 'QA'
        elif key.environment == 'nx-d.pg.com':
            return 'DEV'
        elif key.environment == 'nx-t.pg.com':
            return 'TEST'

    # Required method which will return a non-encrypted password.  This method leverages a encryption key stored as an environmenal variable, which is used to decrypt the password.
    def pw(self):
        key = os.environ.get('PyEncryptionKey') or self.key.get_credential('PyEncryptionKey')
        epw = self.key.get_keyvault_secret('FPM-AUTH-KEY')
        pw = self.decrypt(epw, key)
        return pw

    # Required method for returing a non-encrypted username.
    def un(self):
        return self.key.get_keyvault_secret("FPM-USER-ID")
