# This module is generate by code in the "create_modles.py" file.  Run that file to generate the code in this file.
from dataclasses import dataclass
from datetime import datetime

@dataclass
class Log:
    success: bool=False
    message: str=''
    environment: str=''
    module_name: str=''
    class_name: str=''
    method_name: str=''

    def __str__(self):
        return f"Status: {self.success} Message: {self.message}"

@dataclass
class TestData:
    step:str = ''
    scope:str = ''
    description:str = ''
    expected:str = ''
    actual:str = ''
    test:str = ''
    test_detail:str =''
    timestamp:str=datetime.now().strftime('%Y-%m-%d %H:%M:%S')