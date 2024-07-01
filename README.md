<!-- created by Siraz on June 2021 -->
<!-- version 1.0 -->
## Master Data Automation tool 
## This tool can be used as Web User Interaface 
## python script - using script md_load_main.py

## Contact Information
* **Developer**: Ashley (Accenture - ashley.e.crumholt@accenture.com)
* **Developer**: Siraz (Accenture - siraz.gm@accenture.com)
* **Tester**: Narasimha (Accenture - narasimha.murthy.k.h@accenture.com)

## To run MDAT UI portal follow below steps/commands

# prerequisite to run 
 1. create folders
    a. path="C:/Users/output/"
    b. log_path= "C:/Users/log/"
    c. test_path = "C:/Users/test/"
    d. input_path = "C:/Users/input/"
    e. load_template_path ="C:/Users/loadTemplates/"
    f. ch_dir = "C:/Users/instantclient_19_11"

2. add MD_Load_Key.py file in /MD-Automation_ETL path 

3. Download and place oracle instanclinent in C:/Users/instantclient_19_11 path

4. Install python packages
    pip install -r /MD-Automation_ETL/MD-Automation_UI/MDAuto_UI/requirements.txt

# For Development and Testing purpose
1. To start Django server 
    cd /MD-Automation_ETL/MD-Automation_UI/MDAuto_UI
    python manage.py runserver 8080
2. To start Angular serve 
    cd /MD-Automation_ETL/frontend/MDAutomation
    ng serve -o

# Production purpose
1. To start Django server
    cd /MD-Automation_ETL/MD-Automation_UI/MDAuto_UI
    python manage.py runserver azw-nxautomwinq:8082
2. To start Angular serve 
    cd /MD-Automation_ETL/frontend/MDAutomation
    ng serve --prod --host 0.0.0.0 --disable-host-check

## To run MDAT python script 
    cd /MD-Automation_ETL/MDAutomation_ETL
    python MD_Load_Main.py
