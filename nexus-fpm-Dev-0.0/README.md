# Python FPM-NEXUS MD Pull Technical Documentation
## OPEN ISSUES
* Finished Product Manager (FPM) needs to enhanced to include alternates.  Currently the code is not fetching alternates.
* Need to clean up code to not save json file to the folder when not in DEBUG mode.
* Need to figure out how to store as a package, so it can be leveraged with pip install.

## Table of Contents
* Background Information
* Enovia Information
* Finished Product Manager (FPM) Information
* GITHUB Information
* Python Information

# Background Information
This program and the follow architecture is a temporary solution until such a time that a production grade integration can be deployed.

## Architecture

### Enovia
This is the source data, and the only source data. No othere data sources are leveraged in support of this python code. Data is exposed to FPM via the Enovia Webservices: Ebom, BasicAttributes, PerfSpecExt, Material, and Formula.

### Finished Product Manager (FPM)
 FPM allows a user to request a Finished Product Code (FPC). Once requested, FPM will leverage a seies of http requests to the Enovia Webservices and will pull all relevant pieces of Enovia information from Enovia including: 1) All parts associated with this FPC. 2) all Performance Characteristics, test methods, and plant authorization information associated with each part. FPM then exposes this information via their API in the form of json files.

### nexus-fpm code
The nexus-fmp code will query FPM via the FMP API, and transform the json data to pandas dataframes in a logical table layout for a given finished product code:
* df_parts - Contains all the parts associated with the FPC.
* df_specs - Contains all performance characteristics associated with each part, including performance characteristics inherited from masters.
* df_plants - Contains all plant authorization information for each part.
* df_methods - Contains all methods and method descriptions for each part.
* df_componentEquivalents - Contains all the manufacture and supplier authorization information for each part.

### Acentrure Code
The data is further transformed by the Acenture team to prep the data for loading into LabVantage.

### LabVantage
LabVantage is the ultimate destindation for the data.

# Enovia Information
Enovia is the source system for the all the data this program exposes. Enovia data is accessible via Enovia Webservices (a data handler that runs thru the Boomi bus. The Enovai webservices exposes the data via a https SOAP request and an XML response. However, for the scope of this program, FPM will query the data via Enovai Webservices, and this program will leverage transformed data from FPM.

## Contact Information
* **Integration Manager for NEXUS**: Matthew Chandra (P&G - chandra.mr@pg.com)
* **Integration Manager for Enovia WebServices**: Dietmar Giljohann (P&G - giljohann.d@pg.com)

# Finished Product Manager (FPM) Information
The first step in levering FPM is to download the Finished Product Codes (FPCs) of interest. FPM will then query Enovia webservices, stich the data together, and make the data avilable in json format via an API.

## Contact Information
* **Application Manager**: Greg Pfennig (P&G - pfennig.gw@pg.com)
* **Application Owner**: Bob Glandorf (Fortech - glandorf.br@pg.com)
* **Developer**: William Eddins (weddins@etech-group.com)

## Front End Application Information
* Login URL for TEST: https://3753-fpm-test01.na.pg.com/#/
* Login URL for PROD: https://azw-nxfpmwinsrv.cloud-pg.com/#/

## API Documentation
* https://3753-fpm-test01.na.pg.com/api/docs/index.html

# GITHUB Information

## Contact Information
* Application Manager: Bernard Normand (P&G - normand.b@pg.com)

## REPOSITORY
All of the python code is technical documentation resides in P&G Internal GITHUB repository, **"nexus-fpm"**. This is a private repository. To gain access to this repository you will need to have a P&G Internal GITHUB account. The adminstrator of this repository is Jonathan Ficke (ion:ficke.ja; GITHUB:qanut).

## BRANCHES
All development changes will be made on a **development branch** with the nomenclature **DEV #.#**. The first # will coresponds to the next released version. The second # will refer to the itteration of this development branch. Once the develoment branch has been tested, and passess all of it's test scripts, it will be merged into the master branch. The **master branch** commits will be titled **Release #.#**. The first # refers to major changes. The second # refers to minor changes. NOTE: Major changes will undergo full testing. Minor changes likely will undergo minimal testing.

## CHANGE MANAGEMENT
When a change is release to the Master Branch, a pull request will be generated. Additinoal communication will happen via email to members of the GITHUB repository. All release changes will be documented in the file "change.txt" in main directly of the repository, and will server as the primary source of the change control documentation. Any additional documentation will be referenced from this file.

# Python Information

## Contact Information
* **Developer**: Jonathan Ficke (P&G - ficke.ja@pg.com)

## Installation

### Python Version
The code is developed and maintained using python version 3.7.4 64-bit on Windows 10 leveraging Visual Studio Code.

### Python Libraries
The following python libraries will need to be installed to run the code:
* json
* numpy
* pandas
* requests
* urllib3
* fernet (if using python encryption library)
* getpass (if using python encryption library)

### How to Use
1. Instantiate the class FPM(environment, username, password)
    1. environment must be either 'TEST' or 'PROD'
    2. username is the Finished Product Manager username.
    3. password is the Finished Product Manager password.  NOTE: Being that these data are Highly Restricted, your password should be encrypted and not hard coded.
2. Implement the query(name,revision,etype) in the FPM class.
    1. name is the GCAS of the Finished Product Code
    2. revision is the revision of the Finished Product Code.
    3. etype is the enovia type.
    4. The method will return a dictionary of dataframes containing all the parts, plants, specs, methods, and manufacturers/suppliers.
    5. NOTE: Make sure you log out of FPM once done.
    ```python
    FPM = fpm.FPM('PROD', username, password)
    dictionary_of_dataframes = FPM.query('80329836','002','Finished Product Part')
    FPM.logout()
    ```
    6. NOTE: The query method can take up to a minute or two to run, so please be patient.

- Response will be a dictionary of data frames:
    - IF Sucessful, it iwll return a dictionary of dataframes:
        - df_parts
        - df_specs
        - df_methods
        - df_plants
        - df_componentEquivalents

    - IF cannot find FPC, it will return a list of dictionaries the the following keys:
        - response
        - url
        - error_message
        - EXAMPLE: [{'response': <Response [200]>, 'url': 'https://azw-nxfpmwinsrv.cloud-pg.com/api/users/login', 'error_message': ''}, {'response': <Response [400]>, 'url': 'https://azw-nxfpmwinsrv.cloud-pg.com/api/specifications/99999999,004,Finished Product Part', 'error_message': '"Specification \\"99999999,004,Finished Product Part\\" not found."'}]

## Entity Relationshiop Diagram (ERD) - Text form so it will fit with markdown syntax.  NOTE: Only 1:* for a given Finished Product Code.
* df_parts.NAME 1:* df_specs.NAME
* df_parts.NAME 1:* df_specsdf_methods.NAME
* df_parts.NAME 1:* df_plants.NAME
* df_parts.NAME 1:* df_componentEquivalents.PART_NAME

## Data Dictionary for the FPM.query return DataFrame dictionary.
### df_parts
|Field Name|Field Description|Enovia Definition|Example|
|---|---|---|---|
|ROOT_PARENT_NAME|The GCAS number as a string for the Finished Product Code Searched.|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|80329836|
|ROOT_PARENT_REVISION|The Revision number as a string for the Finished Product Code Searched.|The version number of a technical standard or other object.|002|
|ROOT_PARENT_TYPE|The Enovia type for the Finished Product Code Searched.|ENOVIA Data Object full name, not just the abbreviation, from coded selection list.|Finished Product Part|
|NAME|These are the parts that were found to be associated with the ROOT_PARENT_NAME when the BOM was exploded.|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|10000001|
|REVISION|The revision for the part.|The version number of a technical standard or other object.|009|
|TYPE|The Enovia Type of the Part.|ENOVIA Data Object full name, not just the abbreviation, from coded selection list.|Raw Material|
|STATUS|The lifecycle state of the part at the time of the query.|Field on some ENOVIA Documents that corresponds to the Life Cycle Status on ENOVIA Data Objects.|Release|
|DESCRIPTION|The Enovia Description for the part.|Detailed description for the part/specification.|Water Purified PrimG|
|SAP_DESCRITPION|The SAP Description for the part.  NOTE: The SAP Description is limited to 80 characters.|Description sent to SAP on activation.|Water Purified-PrimG|
|COMPONENT_EQUIVALENTS|Dictionary containing the information for Manufacturers and Suppliers for the given part.||{'manufacturers': [], 'suppliers': [], 'equivalentParts': []}|
|PRODUCT_CATEGORY_PLATFORM|The Product Category Platform.  NOTE: This is a multi-selection list in Enovia, and therefore presented as a list.|---| [Dish Cleaning-Hand, Fabric Enhancer-Liquid]|
|SEGMENT|The segment in the Product Hierarchy under ownership.|---|All Other Fabric Enhancers|
|BRANDS|The brands listed in the Product Hierarchy under ownership.  NOTE: This data is presented as a list in FPM JSON reponse.  However, within Enovia this is a single slection field.  Therefore only the first value in the list is being presented.|---|Downy|
### df_specs
|Field Name|Field Description|Enovia Definition|Example|
|---|---|---|---|
|NAME|These are the parts that were found to be associated with the Finished Product Code when the BOM was exploded.|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|10000001|
|REVISION|The revision for the part.|The version number of a technical standard or other object.|009|
|TYPE|The Enovia Type of the Part.|ENOVIA Data Object full name, not just the abbreviation, from coded selection list.|Raw Material|
|NO|Sequence number to identify the rows of performance characteristics in the specification and in the referenced specification (e.g. inherited specification from a master)|Sequence number to identify the rows in the Dangerous Goods Classification|1|
|CHARACTERISTICS||The CHARACTERISTIC and CHARACTERISTIC SPECIFICS PICKLISTs are a key part of the Performance Specification in the structured technical standards in the Corporate Standards Systems (CSS). They describe the property being tested.  It provides additional detail about the characteristic. There are 2 major groups of characteristic specific filters available. CHARACTERISTIC TYPE, describes the type of test that will be performed, physical test, chemical test, etc. CHARACTERISTIC CATEGORY, separates the Picklist values based on tests performed on Raw Materials, Packaging Materials and Finished Products. CHARACTERISTIC SPECIFICS further defines the sample of which characteristics are being measured. Multiple modifiers can be separated by dashes (no spaces surrounding the dash). Position describes where / which part of the sample is being tested (Drive side, operator side, treated side). It may also describe orientation of materials (Machine direction, Cross-machine direction). If this is a commonly used modifier, it may be part of the base Characteristic. Requirements: Values describe items that are not captured in the test method. (aged) Values describe certain section of the test method. (90 degree) Conditions for completing the test should not be part of the characteristic or characteristic specific. These may be included in Test Method Specifics. Examples include: (aged) 9 hours, Sample dimensions, equipment settings, sample subset size etc. Reference to a specific material will go in the Characteristic Specifics field and not in the Test Method Specifics field. Example: Seal strength~handle-left side back ? Seal Strength would go in the Characteristic field and handle-left side back would go in Characteristic Specifics field. If more than one modifier is needed, they will move from general to specific. This will allow for a more uniform grouping of characteristics specifics in the picklist. Example: Root~Modifier1-Modifier2 Example: Thickness~roll-split ? roll-split is in the Characteristic Specifics field. As a general rule, all letters in the characteristic specifics field should be lower case, unless it is appropriate to capitalize any portion of the value(s). BOTH CHARACTERISTIC AND CHARACTERISTIC SPECIFICS. Acronyms and abbreviation should be avoided whenever possible. If acronyms and abbreviations are needed to comply with 40 character SAP requirement, then GBU specific modifier should be abbreviated or acronymed. Industry standards (if available) followed by GBU standard abbreviations or acronyms should be used. When a word is abbreviated, the abbreviation or acronym should be used consistently wherever the word appears in all characteristics.  Each GBU should develop a single acronym and abbreviation naming conventions for GBU specific modifiers. This list of used abbreviations should be maintained by each GBU Picklist SPOC and used to standardize future requests.  To provide maximum allowable characters spacing available for the modifiers, CSS Picklist owner will manage use of acronyms for selected few roots and modifiers that are industry standard. (examples: CoF, CD etc.)  Special characters should be avoided whenever possible. If needed, its use should be limited as much as possible. The special characters that are currently allowed in this PL are ~&/()+.- and space.|Appearance|
|CHARACTERISTICS_SPECIFICS||The CHARACTERISTIC and CHARACTERISTIC SPECIFICS PICKLISTs are a key part of the Performance Specification in the structured technical standards in the Corporate Standards Systems (CSS). They describe the property being tested.  It provides additional detail about the characteristic. There are 2 major groups of characteristic specific filters available. CHARACTERISTIC TYPE, describes the type of test that will be performed, physical test, chemical test, etc. CHARACTERISTIC CATEGORY, separates the Picklist values based on tests performed on Raw Materials, Packaging Materials and Finished Products. CHARACTERISTIC SPECIFICS further defines the sample of which characteristics are being measured. Multiple modifiers can be separated by dashes (no spaces surrounding the dash). Position describes where / which part of the sample is being tested (Drive side, operator side, treated side). It may also describe orientation of materials (Machine direction, Cross-machine direction). If this is a commonly used modifier, it may be part of the base Characteristic. Requirements: Values describe items that are not captured in the test method. (aged) Values describe certain section of the test method. (90 degree) Conditions for completing the test should not be part of the characteristic or characteristic specific. These may be included in Test Method Specifics. Examples include: (aged) 9 hours, Sample dimensions, equipment settings, sample subset size etc. Reference to a specific material will go in the Characteristic Specifics field and not in the Test Method Specifics field. Example: Seal strength~handle-left side back ? Seal Strength would go in the Characteristic field and handle-left side back would go in Characteristic Specifics field. If more than one modifier is needed, they will move from general to specific. This will allow for a more uniform grouping of characteristics specifics in the picklist. Example: Root~Modifier1-Modifier2 Example: Thickness~roll-split ? roll-split is in the Characteristic Specifics field. As a general rule, all letters in the characteristic specifics field should be lower case, unless it is appropriate to capitalize any portion of the value(s). BOTH CHARACTERISTIC AND CHARACTERISTIC SPECIFICS. Acronyms and abbreviation should be avoided whenever possible. If acronyms and abbreviations are needed to comply with 40 character SAP requirement, then GBU specific modifier should be abbreviated or acronymed. Industry standards (if available) followed by GBU standard abbreviations or acronyms should be used. When a word is abbreviated, the abbreviation or acronym should be used consistently wherever the word appears in all characteristics.  Each GBU should develop a single acronym and abbreviation naming conventions for GBU specific modifiers. This list of used abbreviations should be maintained by each GBU Picklist SPOC and used to standardize future requests.  To provide maximum allowable characters spacing available for the modifiers, CSS Picklist owner will manage use of acronyms for selected few roots and modifiers that are industry standard. (examples: CoF, CD etc.)  Special characters should be avoided whenever possible. If needed, its use should be limited as much as possible. The special characters that are currently allowed in this PL are ~&/()+.- and space.|visual|
|METHODS|A list of dictionaries containing the test method name and the test method revision. Being that this is one:many with respect to a given performance characteristic these data are presented as a list of dictionaries in this field.||[{'name': '60047645', 'revision': '011', 'classification': None}]|
|TEST_METHOD_NAME|A list containing the test method name and the test method revision. Being that this is one:many with respect to a given performance characteristic these data are presented as a list in this field.|The Identification number (GCAS) associated with the Test Method.|['60047645.011']|
|TEST_METHOD_LOGIC||Any or All, to indicate when there are multiple Test Methods specified on a Performance Characteristics whether all test need to be completed or a choice can be made between the test methods depending on the equipment available.|ALL|
|TEST_METHOD_ORIGIN||Origin of the Test Method used to perform the test (i.e. ASTM, USP, P&G).|PG|
|OTHER_TEST_METHOD_NUMBER||Industry number or local number used to identify the Test Method (e.g. USP, FCC, ASTM).|EP 2.2.44|
|TEST_METHOD_SPECIFICS||On the performation characteristic, Additional information about the Test Method (i.e. Characteristic is “pH”, and Test Method Specifics is “10% aqueous”).|Membrane filtration method, section 5.0|
|TEST_METHOD_REFERENCE_DOCUMENT_NAME||The document identifier for a linked Reference Document for the Test Method on a Performance Characteristic|['99296028']|
|SAMPLING||On the Performance Characteristic, Provides sampling instructions such as the what, where, how, when or how many aspects of sampling. Where sampling instructions between Plant and Supplier differ, they are defined here.|1 sample per week|
|SUBGROUP||Refers to the number of specimens averaged together prior to being considered a representative sample for comparison to specifications.|Individual|
|PLANT_TESTING_LEVEL||This column identifies requirements that need to be included as part of acceptance testing by the receiving site/plant. F identifies a requirement within Full Testing- FR identifies a requirement within both Full and Reduced Testing.|FR|
|PLANT_TESTING_RETESTING||On Characteristic Master, Characteristic Master Details, this is a field to indicate when Plant retesting is required if the product has aged in inventory.|12|
|RETESTING_UNIT_OF_MEASURE|M=Months|When retesting is specified on the Performance Charactertic, the UOM is to indicate the durations specified (days, weeks, months, etc.)|M|
|LOWER_SPECIFICATION_LIMIT||A value designating a lower limit below which the process or characteristic performance is unacceptable|1.035|
|LOWER_ROUTINE_RELEASE_LIMIT||Based on QA DQI definitions, the lower limit where a plant can release product without consultation with R&D|1.035|
|LOWER_TARGET||On the Performance Characteristic, when there is a target range (and no set target), this specifies the lower value for the target range.|1.035|
|TARGET||The expected target or mid-point value for a Performance Characteristic.|1.036|
|UPPER_TARGET||On the Performance Characteristic, when there is a target range (and no set target), this specifies the upper value for the target range.|1.037|
|UPPER_ROUTINE_RELEASE_LIMIT||Value used for routine release testing. Must be less or equal to Upper Specification Limit|1.037|
|UPPER_SPECIFICATION_LIMIT||A value designating an upper limit above which the process or characteristic performance is unacceptable|1.037|
|UNIT_OF_MEASURE||Describes how the quantity of a material is tracked or expressed in a system.|Parts per million|
|REPORT_TO_NEAREST||Numeric value to indicate the precision required for measured results.  For example, 0.1 with UoM g would mean report to the nearest tenth of a gram.  The measurement method must be capable of this precision.|0.001|
|REPORT_TYPE||Refers to whether the result of the test should be reported as an ATTRIBUTE or a VARIABLE. The choice of ATTRIBUTE or a VARIABLE affects the content of supplier COAs and Statistical Summary Reports. ATTRIBUTES report only Observed PPM (Avg, SD, Min, Max if measurable). VARIABLES must also report Avg., SD, Cr., Cpk, Tz, Calc ppm).|VARIABLE|
|RELEASE_CRITERIA||A descriptive text entry providing additional information critical to assess pass or failure of the characteristic being tested.  Use of the ‘Structured Release Criteria’ feature within ENOVIA will ensure full compliance with all current SOP syntax requirements.  Please refer to SOP MAT-S-08 for a complete listing of the currently supported structured syntax plans & options, the default parameters, the plan meanings and intended use.  The Release Criteria is an optional field which can be left blank, may contain free-form text, may contain structured syntax or may contain a combination of both structured syntax followed by free text.  When present, the release criteria may be used by downstream consuming system(s) to assess quality data and their compliance with the related specifications.  Both industry standard and P&G defined release plans are supported.  Initially such structured logic has been used for incoming COA (Certificate of Analysis) processes but may be  expanded to other systems such as outbound COAs and/or factor floor QA related data systems.  When specifications are to be consumed by one of these downstream systems, great care must be taken to ensure accurate syntax of the Release Criteria field entries.  Poor formation of this entry can cause unintended release assessments by the downstream systems.  This can include both failures to properly interpret intended release plans as well as applying unintended release logic due to free text entries.  QA SOP MAT-S-08|Conform|
|ACTION_REQUIRED||Defines exactly how each requirement is to be managed or treated.  See also R&D Owned Picklist Action Required.  Any valid picklist value.  All upper letter case.|REPORT|
|CRITICALITY_FACTOR||Defines what is the criticality factor of a characteristics on a formula|INTEGRITY|
|BASIS||The Basis is a field on the Performance Characteristics where the originator can indicate the technical rationale for the Performance Requirement.  |Regulatory - compendial. Check for specificity.|
|TEST_GROUP||Describes at what stage of a process the requirement is to be performed/verified.|['BULK AS MADE']|
|APPLICAITON||Refers to the intended application of a specific requirement. This column identifies requirements that have limited application. For example, if this field says “Germany” for any given requirement, the interpretation would be that requirement would apply to any use of this material in Germany even if the product made with this material was shipped to other countries. Unless otherwise noted in this field, all requirements apply to all uses of the material.  Custom attribute used on Characteristics on a formula|Products containing zinc pyrithione and Oral Care products containing peroxide|
|REFERENCE_SPECIFICATION_TYPE|Indicates where the reference specificaitons come from.|---|Master|
|REFERENCE_NAME|The Enovia name (GCAS) of the reference part.|---|MCUP-00024802|
|REFERENCE_REVISION|The revision of the reference part.|---|001|
|REFERENCE_TYPE|The Enovia Type of the reference part.|---|pgMasterCustomerUnitPart|

### df_methods
|Field Name|Field Description|Enovia Definition|Example|
|---|---|---|---|
|NAME|These are the parts that were found to be associated with the Finished Product Code when the BOM was exploded.|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|10000001|
|REVISION|The revision for the part.|The version number of a technical standard or other object.|009|
|TYPE|The Enovia Type of the Part.|ENOVIA Data Object full name, not just the abbreviation, from coded selection list.|Raw Material|
|TEST_METHOD_NAME|The GCAS of the test method specification|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|60047645|
|TEST_METHOD_REVISION|The revision of the test method specification|The version number of a technical standard or other object.|011|
|DESCRIPTION|The Enovia Description for the Test Method Specification.|Detailed description for the part/specification.|Water Purified PrimG|
|SAP_DESCRITPION|The SAP Description for the Test Method Specification.  NOTE: The SAP Description is limited to 80 characters.|Description sent to SAP on activation.|Water Purified-PrimG|

### df_plants
|Field Name|Field Description|Enovia Definition|Example|
|---|---|---|---|
|NAME|These are the parts that were found to be associated with the Finished Product Code when the BOM was exploded.|For an object in ENOVIA, its name is the GCAS number or tracking number like DOC-00000010.|10000001|
|REVISION|The revision for the part.|The version number of a technical standard or other object.|009|
|TYPE|The Enovia Type of the Part.|ENOVIA Data Object full name, not just the abbreviation, from coded selection list.|Raw Material|
|PLANT_NAME||Identifies Plants that are associated with a Part for activation or use in SAP.|ACCUPAC-MAINLAND-PA-PG MFG CO~1447|
|PLANT_CODE|The SAP Plant Code||1447|
|AUTHORIZED_TO_PRODUCE||Indicates the Plants (either P&G or CM) that have been qualified to produce the part.|FALSE|
|AUTHORIZED_TO_USE||Indication of a plant (P&G or CM) that is give authority to use the Formulation as a Packing site. Those with CM access cannot view the BOM if authorized to use.  Authorized to Use is an attribute to designate sites (P&G or CM) that receive the material, subassembly, or formulation/device from another site and then use it as a component in another formulation or package.|TRUE|
|AUTHORIZED||Attribute on SAP BOM that indicates that authorized plants for the Component on the BOM|TRUE|
|ACTIVATED||This attribute indicates if the object is to be activated (available for use) in SAP for the indicated P&G Plant. Label not used in Enginuity|TRUE|

### df_componentEquivalents
|Field Name|Field Description|Enovia Definition|Example|
|---|---|---|---|
|PART_NAME|||10000816|
|PART_REVISION|||024|
|PART_TYPE|||Raw Material|
|COMPONENT_EQUIVALENT|||manufacturers|
|EQUIVALENT_NAME|||DOW CHEMICAL TEXAS OPERATIONS|
|EQUIVALENT_CODE|||20518400|
|NAME|||MEP-00019262|
|REVISION|||001|
|STATE|||Release|
|PQR_NAME|||PQR-00068798|
|PQR_STATE|||Approved|
|PQR_PLANT_NAME||Identifies Plants that are associated with a Part for activation or use in SAP.|CATALENT ON LTD-WINDSOR-PGCA~3446|
|PQR_PLANT_CODE|SAP Plant Code||3446|
|PQR_PLANT_AUTHORIZED_TO_PRODUCE||Indicates the Plants (either P&G or CM) that have been qualified to produce the part.|FALSE|
|PQR_PLANT_AUTHORIZED_TO_USE||Indication of a plant (P&G or CM) that is give authority to use the Formulation as a Packing site. Those with CM access cannot view the BOM if authorized to use.  Authorized to Use is an attribute to designate sites (P&G or CM) that receive the material, subassembly, or formulation/device from another site and then use it as a component in another formulation or package.|FALSE|
|PQR_PLANT_AUTHORIZED||Attribute on SAP BOM that indicates that authorized plants for the Component on the BOM|TRUE|
|PQR_PLANT_ACTIVATED||This attribute indicates if the object is to be activated (available for use) in SAP for the indicated P&G Plant. Label not used in Enginuity|FALSE|