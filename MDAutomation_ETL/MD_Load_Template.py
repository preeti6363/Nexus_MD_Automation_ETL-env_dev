import pandas as pd
import numpy as np
import time
import numpy as np
from MD_Load_Key import MD_Load_Key
from helper_functions import helper_functions

from Extraction_Verification import Extraction_Verification
from TM_Template_Verification import TM_Template_Verification
from TM_Template_Transformation import TM_Template_Transformation
from TestMethod_Transformation import TestMethod_Transformation

from Prod_Load_Staging import Prod_Load_Staging
from TM_Load_Staging import TM_Load_Staging
from Spec_Load_Staging import Spec_Load_Staging
from SP_Load_Staging import SP_Load_Staging
from Category_Load_Staging import Category_Load_Staging
from Prod_Load import Prod_Load
from TM_Load import TM_Load
from Spec_Load import Spec_Load
from SP_Load import SP_Load
from Category_Load import Category_Load
from Testing import Testing
from Site_Info import Site_Info
from API_Load import API_Load

import logging
import sys
site_info = Site_Info()
key = MD_Load_Key()  # add to security and path
help = helper_functions()
logger = logging.getLogger()

#Instantiate Base Classes
help = helper_functions()
site_info = Site_Info()
logger = logging.getLogger()
key = MD_Load_Key() # add to security and path 
load_boolean = help.load_checker()
# Request Destination Environment
key = help.point_to_environment(key)
test = Testing(help, key)


def load_template_main(load_boolean):
    #---------------------------------------------------------------------------
    # DESCRIPTION: Initiates all of the steps necessary to execute the most 
    #              recent version of the Load Template tool functionality.
    # INPUTS:
    #     
    # OUTPUTS:
    #     
    # NOTES: 
    # REVISION HISTORY
    # Name                Date         Reason                                   Github Commit
    # Matthew Stoddard    14OCT2020    Initial Creation
    #---------------------------------------------------------------------------

    # start timer
    start_process_time = time.time()

    #Instantiate Classes
    tmt = TestMethod_Transformation(help, test, site_info, key)
    ev = Extraction_Verification(help, test, site_info, key)
    tmtemp = TM_Template_Transformation(help, test, site_info, key, ev, tmt)
    tmver = TM_Template_Verification(help, test, site_info, key, ev, tmt, tmtemp)
    tms = TM_Load_Staging(help, test, site_info, key)
    ss = Spec_Load_Staging(help, test, site_info, key)
    cs = Category_Load_Staging(help, test, site_info, key)
    
    # ingest units dictionary
    units_dict = ev.units_pull(key)

    # Read Load Templates excel file
    tm_template_frame = tmtemp.load_template_read()

    # Verify Valid Load Template
    tmver.load_template_verify(tm_template_frame.copy())

    help.excel(tm_template_frame, 'load_template_example_initial')
    # Determine if model methods have been requested
    has_models_boolean = tmtemp.model_methods_requested(tm_template_frame)
    # Create additional fields not specified by template creator
    tm_template_frame = tmtemp.create_tm_fields(tm_template_frame)
    # Recognize methods that are a new version of an existing method
    tm_template_frame = tmtemp.upversion_main(tm_template_frame)
    help.excel(tm_template_frame, 'load_template_example_modified')
    # Apply model method information
    tm_template_frame = tmtemp.apply_manual_model_main(tm_template_frame)
    help.excel(tm_template_frame, 'load_template_example_transformed')

    # PREPARE FOR STAGING
    # cut down and reorder columns
    # Note: Any columns not in order_tm will not be carried through the rest of the program
    order_tm = ['TestMethodID',	'TestMethodDesc', 'TestMethodVersionID','RefKey','Refsys','Department','ProductCategoryPlatform','TestingLabType','WorkAreaType','PLVariant','PLSequence','ParameterListID','ParameterListDesc','ParamListVersionID',	'Cancellable',	'Modifiable',	'IntegratedInstrumentType',	'InstrumentModel',	'ParamSequence',	'Parameter_Consumable_Instrument',	'SuggestedParameter',	'ParameterDesc',	'ParameterType',	'DataType',	'Replicates',	'TMAttribute',	'Units',	'RefType',	'Reportable',	'Mandatory',	'DecimalPlace',	'Calculation',	'DefaultValue',	'InstrumentFieldID',	'QuantityPerRepeat',	'QuantityUnits',	'SeperateContainersperTest',	'SeparateContainersperRepeat',	'DefaultofRepeats',	'DestructiveTest',	'ContainerReuseTest','JoinIndex','JoinKey','frame','Category', 'isCharacterDuplicate',	'isVendorMethod','isInternalMethod','source_label_s_field','isTEKOPartner','match_bool','WORKITEMITEMID','REPEATCOUNT','WORKITEMITEMRULE','LIMITRULEID','LIMITRULEVERSIONID', 'S_PARAMLISTTYPE', 'DISPLAYUNITS','DISPLAYFORMAT','TRANSFORMRULE', 'MM_MatchID','WORKITEMID', 'Model Method ID', 'WORKITEM_FORCENEW', 'MODIFIABLEFLAG', 'WORKITEM_MANDATORY','QCB_VARIANTID','QCB_PARAMLISTID','isCharacterStillDuplicate','isSpecDuplicate','isMatchModel','CREATEWORKSHEETRULE','CREATELESRULE','U_DESCREENAUTOCALCSCOPE','PREFERREDDATAENTRYVIEW','U_ADJUSTREPEATCOUNTSCOPE','S_TRAININGREQFLAG','S_OVERRIDEALLOWEDFLAG','S_CANCELLABLEFLAG','P_CREATEWORKSHEETRULE','S_DEFAULTUSAGETIME','INC_INCUBATIONFLAG','P_TESTINGDEPARTMENTID','P_WORKAREADEPARTMENTID','P_AUTOASSIGNANALYSTID','P_AUTOASSIGNRULE','P_TESTINGLABTYPE','ENTRYSDCID','CALCRULEEDITABLEFLAG','UNCERTAINTYFUNCTION','UNCERTAINTYDISPLAYFORMAT','UNCERTAINTYMANAGEDFLAG','UNCERTAINTYASYMMETRICFLAG','UNCERTAINTYFUNCTIONUPPER','UNCERTAINTYDISPLAYFORMATUPPER','DISPLAYUNDERPARAMNAME','DISPLAYUNDERPARAMTYPE','MAPPINGPARAMID','MAPPINGPARAMTYPE','QCTRANSFERFLAG','EDITORSTYLEID','S_SHIPPABLEFLAG','TESTINGDEPARTMENTID','DUEDTOFFSET','DUEDTOFFSETTIMEUNIT','WORKAREADEPARTMENTID','AUTOASSIGNANALYSTID','AUTOASSIGNRULE','TESTINGLABTYPE','WORKAREATYPE']
    tm_template_frame = tm_template_frame.reindex(order_tm, axis = 1)
    tm_template_frame = tmt.tm_hardcoder(tm_template_frame)
    tm_template_frame = tmt.parameterlistdesc_uniformity(tm_template_frame)
    tm_template_frame = tm_template_frame.fillna('')
    tm_template_frame = help.tm_frame_casting(tm_template_frame)
    #tm_template_frame = tmt.changerequest_locator(tm_template_frame)
    help.excel(tm_template_frame, 'tm_frame_final')

    # Stage Test Methods
    workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table = tms.tm_stage(tm_template_frame, units_dict, site_info.tm_version, help, test, site_info, key)
    # Populate data frames for frame Instruments, Reagents, Attributes
    template_instrument_frame_table = tms.template_instrument_stage(tm_template_frame, help)
    template_reagent_frame_table = tms.template_reagent_stage(tm_template_frame, help)
    template_attribute_table = tms.sdi_attributes_stage(tm_template_frame, help, test, site_info, key)

    # Stage Category Tables
    sdcid_list = ['WorkItem','ParamList','QCMethod']
    staging_frame_list = [workitem_table, paramlist_table, workitem_table]
    id_field_list = ['WORKITEMID', 'PARAMLISTID','WORKITEMID']
    categoryitem_table = cs.create_category_item(staging_frame_list, id_field_list, sdcid_list)
    category_table =  cs.create_category(categoryitem_table)
    help.excel(category_table, 'CAT-category_table')
    help.excel(categoryitem_table, 'CAT-categoryitem_table')

    # OBTAIN EXTRA TABLES TO JOIN TO TEST METHODS
    # these functions cannot be executed if no model methods were applied
    if has_models_boolean == True:
        instrument_frame, reagent_frame, attribute_frame, param_limit_frame = tmt.extra_datframes_creator(ev, tm_template_frame)
        instrument_frame_table = tms.instruments_stage(instrument_frame, help, test, site_info, key)
        reagent_frame_table = tms.reagents_stage(reagent_frame, help, test, site_info, key)
        attribute_frame_table = tms.attributes_stage(attribute_frame, help, test, site_info, key)
        param_limits_table = ss.param_limit_stage(param_limit_frame, help, test, site_info, key)
        #Combine Instruments and Reagents frames from template and model method
        instrument_frame_table = pd.concat([template_instrument_frame_table, instrument_frame_table], ignore_index = True)
        reagent_frame_table = pd.concat([template_reagent_frame_table, reagent_frame_table], ignore_index = True)
        attribute_frame_table = pd.concat([template_attribute_table, attribute_frame_table], ignore_index = True)
    else:
        instrument_frame_table = template_instrument_frame_table
        reagent_frame_table = template_reagent_frame_table
        attribute_frame_table = template_attribute_table
        param_limits_table = pd.DataFrame()


    help.excel(workitem_table, 'TM-workitem_table')
    help.excel(workitemitem_table, 'TM-workitemitem_table') 
    help.excel(paramlist_table, 'TM-paramlist_table') 
    help.excel(paramlistitem_table, 'TM-paramlistitem_table') 
    help.excel(param_table, 'TM-param_table')
    help.excel(instrument_frame_table, 'TM-instrument_frame_table')
    help.excel(reagent_frame_table, 'TM-reagent_frame_table')
    help.excel(attribute_frame_table, 'TM-attribute_frame_table')

    # Instantiate Load Classes
    tml = TM_Load(help, test, site_info, key, logger)
    #l = Category_Load(help, test, site_info, key, logger)
    api_ld = API_Load(help,test, site_info, key, logger)
    
    # Begin Load Process
    if load_boolean == True: # and qc methods is Yes and les is yes
        print('*** BEGIN LOAD PIECE - 10 steps ***')

        print('* 1. Param List API Load Begins *')
        paramlist_table_new = paramlist_table.drop(columns=['Category','CRDepartment'])
        api_ld.paramlist_load(paramlist_table_new, param_table, paramlistitem_table, param_limits_table, help, key, logger)
        
        print('* 2. Test Method Load Begins *')
        tml = TM_Load(help, test, site_info, key,logger)
        workitem_table_new = workitem_table.drop(columns=['QCB_VARIANTID','QCB_PARAMLISTID','Category','CRDepartment'])
        tml.tm_load( workitem_table_new, workitemitem_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, help, test, site_info, key, logger)      

        print('* 3. QC Method API Load Begins *')
        api_ld.qcmethod_load(workitem_table, help, key,logger)

        #print('* 4. Category Load Begins *')
        #ct = Category_Load (help, test, site_info, key,logger)
        #ct.category_load (category_table ,categoryitem_table ,help, test, site_info, key,logger)

        print('* 4. CMT Load Begins *')
        api_ld.cmt_temp_load(workitem_table, paramlist_table, help, key,logger)
        
        print('* 5. LES Worksheet Template API *')
        api_ld.lesworksheet_load(workitem_table, help, key,logger)

        print('*** End Load ***')

                # Build out in future for differences between instrument methods and reportable methods
                # if load_boolean == True and qcmethodLES = 'Y'    
                    
                #     print('*** BEGIN LOAD PIECE - 10 steps ***')
                #     print('* 1. Param List API Load Begins *')
                #     api_ld.paramlist_load(paramlist_table, param_table, paramlistitem_table, param_limits_table, help, key, logger)
                #     print('* 2. Test Method Load Begins *')
                #     tml = TM_Load(help, test, site_info, key,logger)
                #     workitem_table_new = workitem_table.drop(columns=['QCB_VARIANTID','QCB_PARAMLISTID'])
                #     tml.tm_load( workitem_table_new, workitemitem_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, help, test, site_info, key, logger)      
                #     
                #     print('* 4. Category Load Begins *')
                #     ct = Category_Load (help, test, site_info, key,logger)
                #     ct.category_load (category_table ,categoryitem_table ,help, test, site_info, key,logger)

                #     #print('* 9. CMT Load Begins *')
                #     #api_ld.cmt_load(category_table, workitem_table, paramlist_table, assign_tag, help, key,logger)
                    
                #     print('* 5. LES Worksheet Template API *')
                #     api_ld.lesworksheet_load(workitem_table, help, key,logger)

                #     print('*** End Load ***')
    #Display execution time
    end_process_time = time.time()
    print("-----------------------------------")
    print(" Process completed  " + help.time_diff(start_process_time,end_process_time))
    print("-----------------------------------")

load_template_main(load_boolean)



