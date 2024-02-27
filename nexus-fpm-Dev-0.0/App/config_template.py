# This is a sample configuration file for config.py.
# The user will need to make their config.py file in the root directly.
# config.py is on .gitignore, allowing you to code in your encrypted credentials, and environment, without impact the repository.
# There are 3 functions that need to be present.  
#   1) def un() which returns a non-encrypted username.
#   2) def pw() which returns a non-encyprted password.
#   3) def .env() which will return the environment that you want to run against.  Valid options include, a) 'TEST', 'PROD'.  NOTE: The urls for each of these will be encoded in the class FPM in the fpm.py file.

from cryptography.fernet import Fernet
import getpass
import os

# Helper method to creates an encryption key, which can then be stored as an Environmental Variable on a Given Machine.
def create_encryption_key():
    key = Fernet.generate_key().decode()
    print('\nNew Key = ' + str(key))
    print('\n')
    return key

# Helper method to dycrpt passwords.
def decrypt(encrypted_secret,key):
    s = encrypted_secret
    s = s.encode()
    f = Fernet(key)
    s = f.decrypt(s)
    s = s.decode()
    return s

# Helper method to encrypt passwords
def encrypt_new_pw():
    # This is the environmental varable.  You can name it what you want, but for this example it is 'PythonEncryptionKey'
    key = os.environ.get('PythonEncryptionKey')
    pw = getpass.getpass(prompt='\nPlease Enter Your Password: ')
    print('Your Password Was:',pw)
    epw = pw.encode()
    f = Fernet(key.encode())
    epw = f.encrypt(epw)
    epw = epw.decode("utf-8") 
    print('Your Encrypted Password Is:',epw)
    print('\n')

# Required method for returing the envrionment you want to run against.
def env():
    return 'DEV'



# Required method which will return a non-encrypted password.  This method leverages a encryption key stored as an environmenal variable, which is used to decrypt the password.
def pw():
    key = os.environ.get('PythonEncryptionKey')
    epw = 'gAAAAABfxrRBegAKavEnl5s46VHwWpA4Ts_PI6UgR_PN9S3NTr571kzNJVcahPxdLaLdzhR8MCFPPhw5AtHTPxiWcKGCazISoQ=='
    pw = decrypt(epw,key)
    return pw

# Required method for returing a non-encrypted username.
def un():
    return 'shortname.im'

# False: This part is ignored.  NOTE: Must be False when importing this module into another module.  NOTE: By default, this should always be False, unless you are setting up your encryption key.
# True: You can set this true, to run this module independantly to create an encryption key.
if(False):
    # Note: You must have your encryption key set up as an envrionmental variable for this to work.
    create_encryption_key()

# False: This part is ignored.  NOTE: Must be False when importing this module into another module.  NOTE: By default, this should always be False, unless you are setting up your password.
# True: You can set this true, to run this module independantly to uncrypt your password.
if(False):
    # Note: You must have your encryption key set up as an envrionmental variable for this to work.
    encrypt_new_pw()
