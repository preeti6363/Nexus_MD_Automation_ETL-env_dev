import pandas as pd
import time
import sys
from MD_Load_Key import MD_Load_Key
from helper_functions import helper_functions
from Extraction_Verification import Extraction_Verification
from TEKO_Extraction import TEKO_Extraction
from TestMethod_Transformation import TestMethod_Transformation
from Specification_Transformation import Specification_Transformation
from SamplingPlan_Transformation import SamplingPlan_Transformation
from Prod_Load_Staging import Prod_Load_Staging
from TM_Load_Staging import TM_Load_Staging
from Spec_Load_Staging import Spec_Load_Staging
from SP_Load_Staging import SP_Load_Staging
from Category_Load_Staging import Category_Load_Staging
from Testing import Testing
from Site_Info import Site_Info
from Matching_Engine import Matching_Engine
import logging
from Category_Load import Category_Load
from UI_Transformation import UI_Transformation
from datetime import datetime
from TM_Template_Verification import TM_Template_Verification
from TM_Template_Transformation import TM_Template_Transformation
from API_Load import API_Load
pd.options.mode.chained_assignment = None  # default='warn'
import traceback
from pathlib import Path

#Instantiate Base Classes
help = helper_functions()
site_info = Site_Info()
logger = logging.getLogger()
key = MD_Load_Key() # add to security and path 
load_boolean = help.load_checker()
# Request Destination Environment
key = help.point_to_environment(key)
categoryid,cr_desc = help.changerequest_input()

# Instantiate Secondary Classes
test = Testing(help, key)
ev = Extraction_Verification(help, test, site_info, key)
st = Specification_Transformation(help, test, site_info, key)
spt = SamplingPlan_Transformation(help, test, site_info, key)
tmt = TestMethod_Transformation(help, test, site_info, key)
me = Matching_Engine(help, test, site_info, key, tmt, ev)
cs = Category_Load_Staging(help, test, site_info, key)
uit = UI_Transformation(help, test, site_info, key)
ps = Prod_Load_Staging(help, test, site_info, key)
tmtemp = TM_Template_Transformation(help, test, site_info, key, ev, tmt)
tmver = TM_Template_Verification(help, test, site_info, key, ev, tmt, tmtemp)
api_ld = API_Load(help,test, site_info, key, logger)

def main(load_boolean):
    try:
        # start timer
        start_process_time = time.time()  

        # RETRIEVE FINISHED PRODUCT INFO FROM UI
        gcas_list, site_code_list = uit.retrieve_fp_info()

        #check changerequest,categoryid already existing in database
        cat_check, cr_frame = ev.check_existing_Category(key, categoryid, cr_desc)
        changeRequestID = ''
        if not(cr_frame.empty):
            changeRequestID = cr_frame['CHANGEREQUESTID'].values[0]
            print("changeRequestID :", changeRequestID)
            longDescription = cr_frame['LONGDESCRIPTION'].values[0]
            print("longDescription :", longDescription)
            DepartmentID = cr_frame['SECURITYDEPARTMENT'].values[0]
            print("Department :", DepartmentID)
        # PULL SOURCE DATA FROM DATABASE
        # concat_sm is the new arr single matches concatenated with their corresponding labvantage data
        new_arr, units_dict, df_componentEquivalents = ev.data_pull_multiple_fp(gcas_list, site_code_list, help, test, site_info, key)
        help.excel(new_arr,'main new_arr before tm_transform')
        
        #help.excel(units_dict,'main units_dict before tm_transform')
        help.excel(df_componentEquivalents,'main df_componentEquivalents before tm_transform')
        site_code = site_code_list[0]
        # remove dataset already existing in destination LV system
        #new_arr = ev.remove_existing_child_rec(new_arr)
        
        # Exit control when data already exists in target system
        #if new_arr.empty:
        #    print("All Data already exists in the target system")
        #    sys.exit()
        
        # CREATE TEST METHOD INTERMEDIATE TABLE
        tm_frame = tmt.tm_transform(new_arr, help, test, site_info, key, units_dict)

        #Product Choice Page

        #New UI Master "Remove" Page: 
        # Make Master Choices to remove rows and transfer to tm_frame, pulls from saved masters
        master_frame, tm_new_arr = tmt.master_remove_stage(tm_frame, new_arr)

        #UI should display same fields on Master Page as the other Remove TM Page, just point to master_frame
        #PRESS NEXT TO GO TO NEXT PAGE
        tm_frame = tmt.master_remove_exec(master_frame,tm_frame,tm_new_arr)
        
        help.excel(tm_frame,'finaltm after masterremove')      
        #tm_frame goes to regular remove page with default Y (check boxes) checked from the choice of the masters, 
        # and filter all Remove rows to the bottom of the selection

        # PERFORM TEST METHOD MATCHING
        match_frame, tm_frame = me.matching_engine_main(tm_frame, new_arr)
        help.excel(match_frame, 'match_frame')
        help.excel(tm_frame,'finaltm after match')

        # MASTER & MAIN TM REVIEW
        #Master tm_frame review
        master_tmrev = tmt.master_tmrev_stage(tm_frame)

        #Remove columns and duplicates to create the output for tmrev main page
        main_tmrev = tmt.main_tmrev_stage(tm_frame)

        #Choices from the master page are pushed to tm_frame
        tm_frame = tmt.master_tmrev_exec(tm_frame,master_tmrev,main_tmrev)
        help.excel(tm_frame,'finaltm after TM_REV') 

        #Verify that a users choices in tmrev are valid (under 40 char and do not already exist in mdps) 
        tmt.tmid_verify(tm_frame)

        # MODEL MATCHING
        # filter out methods not eligible for model matching 
        tm_frame_for_model_match = tmt.model_match_prepper(tm_frame, new_arr)
        # perform model matching
        tm_frame_model_matched = tmt.model_matching_main(tm_frame_for_model_match, ev, help, wi_list='', ui = False)
        # append the left out single matches and vendor methods
        tm_frame = tmt.model_match_method_recovery(tm_frame_model_matched, tm_frame)

        # TEKO
        # Extract and transform TEKO Data
        #teko = TEKO_Extraction(help, test, site_info, key)
        #teko_frame_pull = teko.data_pull(key)
        #teko_frame = teko.teko_unit_mapping(teko_frame_pull, units_dict)
        #teko_frame = teko.teko_datatype_transformation(teko_frame)		
        # merge in teko data
        #tm_frame = teko.teko_merge(teko_frame, tm_frame, help)
        
        # PREPARE TEST METHOD FRAME FOR SPECS, SPs
        # reorder columns
        
    # ### Input Excel Review sheets with tm_frame data changed
    #     #Removes Unused Rows
    #     tm_frame, new_arr, match_frame = tmt.choice_remove_ex(tm_frame, new_arr, match_frame)
    #     #Rematches NEXUS Methods
    #     tm_frame, match_frame = tmt.choice_rematch_ex(tm_frame, match_frame, new_arr)     
    #     #Renames test methods, refkey, tmdescription
    #     tm_frame = tmt.choice_tmparamid_ex(tm_frame)
    #     #Assigns New Models
        tm_frame = tmt.choice_model_ex(tm_frame, new_arr)  
        tm_frame = tmt.model_match_method_recovery(tm_frame, tm_frame)
    
        # hardcode blank values
        tm_frame = tmt.tm_hardcoder(tm_frame)
        # enforce uniformity across the refkey
        #tm_frame = tmt.refkey_uniformity(tm_frame)
        # enforce uniformity across the parameterlist description (accounts for changes to PL Variant from models / TEKO)
        tm_frame = tmt.parameterlistdesc_uniformity(tm_frame)
        # assign verions
        tm_frame = tmt.version_assign(tm_frame)
        # manage PLSequence creation
        tm_frame = tmt.create_PLSequence(tm_frame)

        order_tm = ['TestMethodID','TestMethodDesc','TestMethodVersionID','RefKey','Department','ProductCategoryPlatform','TestingLabType','WorkAreaType','PLVariant','PLSequence','ParameterListID','ParameterListDesc','ParamListVersionID','Cancellable','Modifiable','IntegratedInstrumentType','InstrumentModel','ParamSequence','Parameter_Consumable_Instrument','SuggestedParameter','ParameterDesc','ParameterType','DataType','Replicates','TMAttribute','Units','RefType','Reportable','Mandatory','DecimalPlace','Calculation','DefaultValue','InstrumentFieldID','QuantityPerRepeat','QuantityUnits','SeperateContainersperTest','SeparateContainersperRepeat','DefaultofRepeats','DestructiveTest','ContainerReuseTest','Refsys','frame','isCharacterDuplicate','isVendorMethod','isInternalMethod','source_label_s_field','isTEKOPartner','match_bool','orig_datatype','orig_TestMethodID','orig_Param_Cons_ins','orig_TestMethodDesc','orig_RefKey','orig_RefSys','GeneratedTMID','GeneratedTMID2','MASTER_GCAS','MASTER_VERSION','WORKITEMID','JoinIndex','JoinKey','WORKITEMITEMID','REPEATCOUNT','WORKITEMITEMRULE','LIMITRULEID','LIMITRULEVERSIONID','S_PARAMLISTTYPE','DISPLAYUNITS','DISPLAYFORMAT','TRANSFORMRULE','MM_MatchID','WORKITEM_FORCENEW','MODIFIABLEFLAG','WORKITEM_MANDATORY','QCB_VARIANTID','QCB_PARAMLISTID','isCharacterStillDuplicate','isMatchModel','CREATEWORKSHEETRULE','CREATELESRULE','U_DESCREENAUTOCALCSCOPE','PREFERREDDATAENTRYVIEW','U_ADJUSTREPEATCOUNTSCOPE','S_TRAININGREQFLAG','S_OVERRIDEALLOWEDFLAG','S_CANCELLABLEFLAG','P_CREATEWORKSHEETRULE','S_DEFAULTUSAGETIME','INC_INCUBATIONFLAG','P_TESTINGDEPARTMENTID','P_WORKAREADEPARTMENTID','P_AUTOASSIGNANALYSTID','P_AUTOASSIGNRULE','P_TESTINGLABTYPE','ENTRYSDCID','CALCRULEEDITABLEFLAG','UNCERTAINTYFUNCTION','UNCERTAINTYDISPLAYFORMAT','UNCERTAINTYMANAGEDFLAG','UNCERTAINTYASYMMETRICFLAG','UNCERTAINTYFUNCTIONUPPER','UNCERTAINTYDISPLAYFORMATUPPER','DISPLAYUNDERPARAMNAME','DISPLAYUNDERPARAMTYPE','MAPPINGPARAMID','MAPPINGPARAMTYPE','QCTRANSFERFLAG','EDITORSTYLEID','S_SHIPPABLEFLAG','TESTINGDEPARTMENTID','DUEDTOFFSET','DUEDTOFFSETTIMEUNIT','WORKAREADEPARTMENTID','AUTOASSIGNANALYSTID','AUTOASSIGNRULE','TESTINGLABTYPE']
        tm_frame = tm_frame.reindex(order_tm, axis = 1)

        # CREATE TEST METHOD MATCH DATAFRAME USING EXISTING NEXUS LABVANTAGE TEST METHOD DATA
        tm_frame_match = tmt.tm_sm_transform(match_frame,help)
        #help.excel(tm_frame_match, 'tm_frame_sm')

    ### Optional additional developer review/modifications to the entire tm_frame without review column header modification    
        #help.excel(tm_frame, 'tm_frame')
        # choose tm_frame from input path if exists
        #tm_frame = help.tm_frame_selection(tm_frame)

    # ### SME REVIEW OUTPUTS
    #     review_frame = tmt.sme_review_output(tm_frame, new_arr, gcas_list, site_code_list)
    #     help.excel(review_frame,'review_frame')
    #     print ('***$ Review Files Output $***')

        # Print tm_new_arr+Matches - Dev/testing review output
        help.excel(pd.merge(tm_frame, new_arr, left_on = ['JoinIndex', 'JoinKey'], right_on = ['index1','S_GCAS'], how = 'left'), 'tm_frame_new_arr+Matches')  
         
        # PERFORM PRODUCT STAGING
        prod_frame = ps.prod_stage(new_arr, site_info.prod_version, help, test, site_info, key)
        # CONDUCT PRE-EXECUTION CHECKLIST WITH UI
        prod_frame, tm_frame, new_arr = uit.pre_execution_checklist_main(prod_frame, tm_frame, new_arr)
        #PRODUCT VARIANT STAGING TABLES
        pv_frame,update_pv_frame,prod_frame = ps.pv_stage(new_arr, df_componentEquivalents, site_info.prod_version, prod_frame, help, test, site_info, key)
        help.excel(prod_frame, 'P-prod_frame')
        help.excel(pv_frame, 'P-pv_frame')
        help.excel(update_pv_frame, 'P-update_pv_frame') 

        # REMOVE EXISTING NEXUS TEST METHODS FROM tm_frame
        ''' we do not want these test methods to be loaded, because they already exist, 
        these will be handled in match_frame for the specifications and sampling plans, 
        see tm_sm_transform  '''
        indexNames = tm_frame[ tm_frame['match_bool'] == 'T' ].index
        # Delete these row indexes from dataFrame
        tm_frame.drop(indexNames , inplace=True)

        # OBTAIN EXTRA TABLES TO JOIN TO TEST METHODS
        instrument_frame, reagent_frame, attribute_frame, param_limit_frame = tmt.extra_datframes_creator(ev, tm_frame)

        # CREATE SPECIFICATION INTERMEDIATE TABLE
        st = Specification_Transformation(help, test, site_info, key)
        spec_frame = st.spec_transform(new_arr, tm_frame,  help, test, site_info, key)
        if len(match_frame) > 0:
            # Create specs that attach to existing LV Test Methods/Parameter Lists
            spec_frame_match = st.spec_transform_sm(match_frame, help)
            # Merge those two dataframes together to create official specification intermediate frame
            spec_frame_merged = st.spec_merge(spec_frame, spec_frame_match)

        # CREATE SAMPLING PLAN INTERMEDIATE TABLE
        spt = SamplingPlan_Transformation(help, test, site_info, key)
        # create sampling plan dataframe that attaches to new methods
        sampling_plan_frame = spt.sp_transform(new_arr, tm_frame, spec_frame, help, test, site_info, key)
        # create sampling plan dataframe that attaches to existing methods in LV
        if len(match_frame) > 0:
            # only run this portion of the code if there are matches to process
            sampling_plan_frame_match = spt.sp_transform(match_frame, tm_frame_match, spec_frame_match, help, test, site_info, key)
            # merge those two dataframes to create official sampling plan intermediate frame
            sampling_plan_frame_merged = spt.sp_merge(sampling_plan_frame, sampling_plan_frame_match, help)
            spec_frame = spec_frame_merged
            sampling_plan_frame = sampling_plan_frame_merged
            
        # OUTPUT TEST METHOD DATAFRAME FOR TESTING
        help.excel(pd.merge(tm_frame, new_arr, left_on = ['JoinIndex', 'JoinKey'], right_on = ['index1','S_GCAS'], how = 'left'), 'tm_frame_new_arr')
     
        # REMOVE EXISTING SPEC AND SAMPLING PLAN RECORDS
        # Remove specifications already existings in LV system
        spec_frame = ev.remove_existing_specs(spec_frame)
        # Remove sampling plans already existings in LV system
        sampling_plan_frame = ev.remove_existing_sampling_plans(sampling_plan_frame)
   
        # OUTPUT MERGED SPEC AND SAMPLING PLAN DATAFRAMES FOR TESTING
        spec_frame_new_arr = spec_frame.merge(new_arr, left_on = ['JoinIndex','JoinKey'], right_on = ['index1','S_GCAS'], how = 'left')
        sampling_plan_frame_new_arr = sampling_plan_frame.merge(new_arr, left_on = ['JoinIndex', 'JoinKey'], right_on = ['index1', 'S_GCAS'], how = 'left')
        help.excel(spec_frame_new_arr, 'spec_frame_new_arr')
        help.excel(sampling_plan_frame_new_arr, 'sampling_plan_frame_new_arr')
        
        # STAGING FOR LOAD
        #TEST METHOD LOAD TABLES
        tms = TM_Load_Staging(help, test, site_info, key)
        workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table = tms.tm_stage(tm_frame, units_dict, site_info.tm_version,  help, test, site_info, key)
        instrument_frame_table = tms.instruments_stage(instrument_frame, help, test, site_info, key)
        reagent_frame_table = tms.reagents_stage(reagent_frame, help, test, site_info, key)
        attribute_frame_table = tms.attributes_stage(attribute_frame, help, test, site_info, key)
        # Add Report Group CoA Attributes to Parameter Lists
        attribute_frame_table = attribute_frame_table.append(tms.sdi_attributes_stage(tm_frame, help, test, site_info, key), ignore_index = True)
        help.excel(workitem_table, 'TM-workitem_table') 
        help.excel(workitemitem_table, 'TM-workitemitem_table') 
        help.excel(paramlist_table, 'TM-paramlist_table') 
        help.excel(paramlistitem_table, 'TM-paramlistitem_table') 
        help.excel(param_table, 'TM-param_table')
        help.excel(instrument_frame_table, 'TM-instrument_frame_table')
        help.excel(reagent_frame_table, 'TM-reagent_frame_table')
        help.excel(attribute_frame_table, 'TM-attribute_frame_table')

        #SPEC LOAD TABLES
        ss = Spec_Load_Staging(help, test, site_info, key)
        spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table = ss.spec_stage(spec_frame, units_dict, site_info.spec_version,  help, test, site_info, key)
        param_limits_table = ss.param_limit_stage(param_limit_frame, help, test, site_info, key)
        help.excel(spec_table, 'SPEC-spec_table')
        help.excel(specrule_table, 'SPEC-specrule_table')
        help.excel(specparamitems_table, 'SPEC-specparamitems_table')
        help.excel(specparamlimits_table, 'SPEC-specparamlimits_table')
        help.excel(speclimittype_table, 'SPEC-speclimittype_table')
        help.excel(param_limits_table, 'SPEC-param_limits_table')

        #SAMPLING PLAN LOAD TABLES
        sps = SP_Load_Staging(help, test, site_info, key)
        samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table = sps.sp_stage(sampling_plan_frame, site_info.sp_version,  help, test, site_info, key)
        help.excel(samplingplan_table, 'SP-samplingplan_table') 
        help.excel(processstage_table, 'SP-processstage_table') 
        help.excel(spdetail_table, 'SP-spdetail_table') 
        help.excel(spitem_table, 'SP-spitem_table') 
        help.excel(spdetailitem_table, 'SP-spdetailitem_table') 

        #Create Review Data Before Load file for user
        help.create_review_file(pv_frame,prod_frame,tm_frame,new_arr,spec_frame_new_arr,sampling_plan_frame_new_arr)
        
        # #Stage Category Tables
        # sdcid_list = ['WorkItem','ParamList','LV_SamplingPlan','SpecSDC','LV_ProdVariant','Product']
        # staging_frame_list = [workitem_table, paramlist_table,samplingplan_table,spec_table,pv_frame, prod_frame]
        # id_field_list = ['WORKITEMID','PARAMLISTID','S_SAMPLINGPLANID','SPECID','S_PRODVARIANTID','S_PRODUCTID']
        # staging_frame_list, assign_tag = cs.tag_category(staging_frame_list)
        # categoryitem_table = cs.create_category_item(staging_frame_list, id_field_list, sdcid_list)
        # category_table =  cs.create_category(categoryitem_table)
        # help.excel(category_table, 'CAT-category_table')
        # help.excel(categoryitem_table, 'CAT-categoryitem_table')

        # LOAD Verification
        tmver.load_verify(tm_frame.copy(),pv_frame.copy())

        # LOAD
        if load_boolean == True:
            #load(prod_frame, pv_frame, workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table, spec_table, specrule_table, specparamitems_table, specparamlimits_table, samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, param_limits_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, speclimittype_table, gcas_list, site_code_list, cat_check, categoryid)
            load(prod_frame, pv_frame, update_pv_frame, workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table, spec_table, specrule_table, specparamitems_table, specparamlimits_table, samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, param_limits_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, speclimittype_table, site_code, cat_check, categoryid, changeRequestID, cr_frame, site_code_list)
        #Display execution time
        end_process_time = time.time()    
        print("-----------------------------------")
        print(" Process Completed  " + help.time_diff(start_process_time,end_process_time))
        print("-----------------------------------")
    except Exception as e:
        print(traceback.format_exc())
        print("MD_Load_Main Exception : ", str(e))


#def load(prod_frame, pv_frame,  workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table, spec_table, specrule_table, specparamitems_table, specparamlimits_table, samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, param_limits_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, speclimittype_table, gcas_list, site_code_list, cat_check, categoryid):
def load(prod_frame, pv_frame, update_pv_frame, workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table, spec_table, specrule_table, specparamitems_table, specparamlimits_table, samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, param_limits_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, speclimittype_table, site_code, cat_check, categoryid, changeRequestID, cr_frame, site_code_list):
    print('**!! BEGIN LOAD - 10 steps !!**')
    
    if cr_frame.empty:
        print('* Change Request API Load Begins *')
        changeRequestID = api_ld.cr_creation(cr_desc, site_code_list[0], key, logger)
        print("changeRequestID :", changeRequestID)
        print("longDescription :", cr_desc)
        print("Department :", site_code_list[0])

    print("-----------------------------------")
    print('* 1. Param List API Load Begins *')
    api_ld.paramlist_load(paramlist_table, param_table, paramlistitem_table, param_limits_table, help, key, logger)

    print("-----------------------------------")
    print('* 2. Test Method API Load Begins *')
    api_ld.workitem_load(workitem_table, workitemitem_table, instrument_frame_table, reagent_frame_table, attribute_frame_table, help, key, logger)
    
    print("-----------------------------------")
    print('* 3. Spec API Load Begins *')
    api_ld.spec_load(spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table, help, key, logger)

    print("-----------------------------------")
    print('* 4. Sampling Plan API Load Begins *')
    api_ld.samplingplan_load(samplingplan_table, processstage_table, spdetail_table, spitem_table, spdetailitem_table, help, key,logger)
    
    print("-----------------------------------")
    print('* 5. QC Method API Load Begins *')
    api_ld.qcmethod_load(workitem_table, help, key,logger)

    print("-----------------------------------")
    print('* 6. Product API Load Begins *')
    api_ld.product_load(prod_frame, help, key, logger)   
    
    print("-----------------------------------")
    print('* 7. Category API Load Begins *')
    if  cat_check == 'Not Exist':
        api_ld.category_load(categoryid, help, key, logger)
    else:
       print('Category already present')
    
    print("-----------------------------------")
    print('* 8. Product Variant API Load Begins *')
    api_ld.prodvariant_load(pv_frame,update_pv_frame, categoryid, help, key, logger)

    print("-----------------------------------")
    print('* 9. CMT API Load Begins *')
    api_ld.cmt_load(samplingplan_table, spec_table, workitem_table, paramlist_table, prod_frame, site_code, categoryid, changeRequestID, help, key, logger)
    
    print("-----------------------------------")
    print('* 10. LES Worksheet Template API Load Begins *')
    api_ld.lesworksheet_load(workitem_table, help, key,logger)

    print('***!! End Load !!***')

main(load_boolean)

