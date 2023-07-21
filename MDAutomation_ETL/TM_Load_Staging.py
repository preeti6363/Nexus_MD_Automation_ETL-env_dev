import pandas as pd
import numpy as np
from datetime import date
today = date.today()
class TM_Load_Staging:
    def __init__(self, help, test, site_info, key):
        self.help = help
        self.test = test
        self.site_info = site_info
        self.key = key

    def tm_stage(self,tm_frame, units_dict, tm_version, help, test, site_info, key):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: formats the test method frame into several different tables corresponding with lab vantage structure 
        # INPUTS:  
        #     tm_frame - intermediate table of test methods
        #     units_dict - units conversion dictionary to correspond with Nexus
        #     tm_version - prefix we sometimes add to ID fields when testing the tool
        #     help, test, site_info, key - instantiated classes that contain useful functions/ info 
        # OUTPUTS:   
        #     workitem_table - all test methods
        #     paramlist_table - all parameter lists (generally same as test methods)
        #     workitemitem_table - all test methods with variant information (connect to instruments, reagents etc.)
        #     paramlistitem_table - contains parameters that exist within a parameter list
        # NOTES: <any caveats to running of this script>  
        # REVISION HISTORY  
        # Name            Date         Reason    Github Commit  
        # Patrick Bray    Jun-2020  Created      UKN
        # Patrick Bray    2-Sep-2020    Added ordering to workitems     Workitem_table Ordering for load defect
        #--------------------------------------------------------------------------- 
        tm_frame['TestMethodID']= tm_frame['TestMethodID'].str.replace('&amp;', 'and') 
        tm_frame['TestMethodDesc']= tm_frame['TestMethodDesc'].str.replace('&amp;', 'and')
        tm_frame['TestMethodID']= tm_frame['TestMethodID'].str.replace('&', ' and ') 
        tm_frame['TestMethodDesc']= tm_frame['TestMethodDesc'].str.replace('&', ' and ')
        
        tm_frame_w = tm_frame[(tm_frame['MM_MatchID'] != 'Enovia Param Match')]
        
        #test method load - need to load 5 tables
        # workitem_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMDESC','WORKITEMTYPEFLAG','NOTES','AUDITSEQUENCE','TEMPLATEFLAG','CREATEDT','CREATEBY','CREATETOOL','MODDT','MODBY','MODTOOL','DUEDTOFFSET','DUEDTOFFSETTIMEUNIT','QUANTITY','QUANTITYUNITS','QUANTITYTYPE','CONTAINERSPERTESTFLAG','CONTAINERSPERREPEATFLAG','NUMREPEATS','DESTRUCTIVETESTFLAG','REUSECONTAINERFLAG','CREATEWORKSHEETRULE','ACTIVEFLAG','WORKITEMVERSIONID','CREATELESRULE','U_PROCEDURESOURCE','U_PROCEDURENUMBER','TESTINGLABTYPE','WORKAREATYPE','U_DESCREENAUTOCALCSCOPE','WORKITEMUSEFLAG'])
        workitem_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMDESC','WORKITEMTYPEFLAG','NOTES','AUDITSEQUENCE','TEMPLATEFLAG','CREATEDT','CREATEBY','CREATETOOL','MODDT','MODBY','MODTOOL','DUEDTOFFSET','DUEDTOFFSETTIMEUNIT','QUANTITY','QUANTITYUNITS','QUANTITYTYPE','CONTAINERSPERTESTFLAG','CONTAINERSPERREPEATFLAG','NUMREPEATS','DESTRUCTIVETESTFLAG','REUSECONTAINERFLAG','CREATEWORKSHEETRULE','ACTIVEFLAG','WORKITEMVERSIONID','CREATELESRULE','U_PROCEDURESOURCE','U_PROCEDURENUMBER','TESTINGLABTYPE','U_DESCREENAUTOCALCSCOPE','WORKITEMUSEFLAG'])
        workitemitem_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMITEMID','WORKITEMITEMDESC','SDCID','KEYID1','KEYID2','KEYID3','MANDATORYFLAG','FORCENEWFLAG','USERSEQUENCE','MODDT','MODBY','MODTOOL','CREATEDT','CREATEBY','CREATETOOL','AUDITSEQUENCE','WORKITEMVERSIONID','REPEATCOUNT','WORKITEMITEMRULE'])
        paramlist_table = pd.DataFrame(columns = ['PARAMLISTID','PARAMLISTVERSIONID','VARIANTID','LIMITRULEID','LIMITRULEVERSIONID','APPROVALTYPEID','PARAMLISTDESC','MODIFIABLEFLAG','AUDITSEQUENCE','CREATEDT','CREATEBY','CREATETOOL','MODDT','MODBY','MODTOOL','VERSIONSTATUS','S_PARAMLISTTYPE','S_TRAININGREQFLAG','S_OVERRIDEALLOWEDFLAG','S_INSTRUMENTTYPE','S_CANCELLABLEFLAG','S_INSTRUMENTMODEL','CREATEWORKSHEETRULE','ACTIVEFLAG','S_DEFAULTUSAGETIME','INC_INCUBATIONFLAG','TESTINGDEPARTMENTID','WORKAREADEPARTMENTID','AUTOASSIGNANALYSTID','AUTOASSIGNRULE','TESTINGLABTYPE'])
        paramlistitem_table = pd.DataFrame(columns = ['PARAMLISTID','PARAMLISTVERSIONID','VARIANTID','PARAMID','PARAMTYPE','ALIASID','NUMREPLICATES','MANDATORYFLAG','DISPLAYUNITS','DATATYPES','DEFAULTVALUE','DISPLAYFORMAT','OPERATORRULE','TRANSFORMRULE','ENTRYSDCID','ENTRYREFTYPEID','CALCRULE','MEASUREMENTACTIONID','USERSEQUENCE','AUDITSEQUENCE','TRANSFORMDEFERFLAG','MODDT','MODBY','MODTOOL','CREATEDT','CREATEBY','CREATETOOL','INSTRUMENTFIELDID','CALCRULEEDITABLEFLAG','UNCERTAINTYFUNCTION','UNCERTAINTYDISPLAYFORMAT','UNCERTAINTYMANAGEDFLAG','UNCERTAINTYASYMMETRICFLAG','UNCERTAINTYFUNCTIONUPPER','UNCERTAINTYDISPLAYFORMATUPPER','DISPLAYUNDERPARAMNAME','DISPLAYUNDERPARAMTYPE','MAPPINGPARAMID','MAPPINGPARAMTYPE','REPORTFLAG','QCTRANSFERFLAG','EDITORSTYLEID','U_ADHOCSPEC'])
        param_table = pd.DataFrame(columns = ['PARAMID','PARAMDESC','CREATEDT','CREATEBY','CREATETOOL','MODDT','MODBY','MODTOOL','ACTIVEFLAG'])

        workitem_table['WORKITEMID'] = tm_version + tm_frame_w['TestMethodID']
        workitem_table['WORKITEMDESC'] = tm_frame_w['TestMethodDesc'] #PB_EDIT removed version
        workitem_table['WORKITEMTYPEFLAG'] = 'W'
        workitem_table['AUDITSEQUENCE'] = 1
        workitem_table['TEMPLATEFLAG'] = 'N'
        workitem_table['ACTIVEFLAG'] = 'Y'
        workitem_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        workitem_table['CREATEBY'] = 'MD_AUTOMATION'
        workitem_table['CREATETOOL'] = 'AddSDI'
        workitem_table['MODDT'] = today.strftime("%d-%b-%Y")
        workitem_table['MODBY'] = 'MD_AUTOMATION'
        workitem_table['MODTOOL'] = 'AddSDI'
        workitem_table['WORKITEMVERSIONID'] = tm_frame_w['TestMethodVersionID'].astype(int)
        print('The version in test method' ,workitem_table['WORKITEMVERSIONID'] )
        workitem_table['U_PROCEDURESOURCE'] = tm_frame_w['Refsys']
        workitem_table['U_PROCEDURENUMBER'] = tm_frame_w['RefKey']
        #Need real values for the below
        workitem_table['WORKITEMUSEFLAG'] = 'T'
        workitem_table['CREATELESRULE'] = 'On Demand'
        workitem_table['CREATEWORKSHEETRULE'] = 'On Demand'
        workitem_table['VERSIONSTATUS'] = 'P'
        workitem_table['WORKITEMID'] = workitem_table['WORKITEMID'].str.slice(0,40)
        workitem_table['NOTES'] = tm_frame_w['WORKITEMID']
        workitem_table['QCB_PARAMLISTID'] = tm_version + tm_frame_w['QCB_PARAMLISTID']
        workitem_table['QCB_VARIANTID'] = tm_frame_w['QCB_VARIANTID']
        if ('Category' in tm_frame_w.columns):
            workitem_table['Category'] = tm_frame_w['Category']
            workitem_table['CRDepartment'] = tm_frame_w['Department']

        workitem_table = workitem_table.fillna('')
        workitem_table = help.cleanup_dataframe(workitem_table)
        # Order the table as such allows for, in the case of duplicated workitemid's, the fields with the model method or source information to be laoded
        # and the otehrs to throw the integrity error
        workitem_table = workitem_table.sort_values(by = ['NOTES', 'U_PROCEDURESOURCE', 'U_PROCEDURENUMBER'], ascending = False)

        workitemitem_table['WORKITEMID'] = tm_version + tm_frame_w['TestMethodID']
        workitemitem_table['WORKITEMVERSIONID'] = tm_frame_w['TestMethodVersionID'].astype(int)
        print('The version in test method1', workitem_table['WORKITEMVERSIONID'])
        workitemitem_table['WORKITEMITEMDESC'] = tm_frame_w['ParameterListDesc'].str.slice(0,80)
        workitemitem_table['WORKITEMITEMID'] = self.help.cast_to_int(tm_frame_w['WORKITEMITEMID'])
        workitemitem_table['SDCID'] = 'ParamList'
        workitemitem_table['KEYID1'] = tm_version + tm_frame_w['ParameterListID']
        workitemitem_table['KEYID2'] = tm_frame_w['ParamListVersionID'].astype(int)
        workitemitem_table['KEYID3'] = tm_frame_w['PLVariant'].str.slice(0,40)
        workitemitem_table['MANDATORYFLAG'] = tm_frame_w['WORKITEM_MANDATORY']
        workitemitem_table['FORCENEWFLAG'] = tm_frame_w['WORKITEM_FORCENEW']
        workitemitem_table['MODDT'] = today.strftime("%d-%b-%Y")
        workitemitem_table['MODBY'] = 'MD_AUTOMATION'
        workitemitem_table['MODTOOL'] = 'AddSDI'
        workitemitem_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        workitemitem_table['CREATEBY'] = 'MD_AUTOMATION'
        workitemitem_table['CREATETOOL'] = 'AddSDI'
        workitemitem_table['AUDITSEQUENCE'] = 1
        workitemitem_table['REPEATCOUNT'] = tm_frame_w['REPEATCOUNT']
        workitemitem_table['WORKITEMITEMRULE'] = tm_frame_w['WORKITEMITEMRULE']
        workitemitem_table['WORKITEMID'] = workitemitem_table['WORKITEMID'].str.slice(0,40)
        workitemitem_table['KEYID1'] = workitemitem_table['KEYID1'].str.slice(0,40)

        # Set User Sequence
        workitemitem_table['WORKITEMITEMID'] = workitemitem_table['WORKITEMITEMID'].astype(str)
        workitemitem_table['USERSEQUENCE'] = tm_frame_w['PLSequence']

        # Remove "QC Param Batch" Parameter from the workitemitemtable
        workitemitem_table = workitemitem_table[~workitemitem_table['KEYID3'].str.startswith('QC')]
        
        #REMOVE A1
        paramlist_table['PARAMLISTID'] = (tm_version + tm_frame_w['ParameterListID']).str.slice(0,40)
        paramlist_table['PARAMLISTVERSIONID'] = tm_frame_w['ParamListVersionID'].astype(int)
        paramlist_table['VARIANTID'] = tm_frame_w['PLVariant'].str.slice(0,40)
        paramlist_table['LIMITRULEID'] = tm_frame_w['LIMITRULEID']
        paramlist_table['LIMITRULEVERSIONID'] = tm_frame_w['LIMITRULEVERSIONID']
        paramlist_table['APPROVALTYPEID'] = tm_frame_w.apply(lambda x: 'PeerApp' if (x['PLVariant'] == 'Reportable') else '',axis=1)
        #paramlist_table['APPROVALTYPEID'] = 'PeerApp'
        #paramlist_table.loc[paramlist_table['VARIANTID'] != 'Reportable']['APPROVALTYPEID'] = ''
        paramlist_table['PARAMLISTDESC'] = (tm_frame_w['ParameterListDesc']).str.slice(0,80)
        paramlist_table['AUDITSEQUENCE'] = 1
        paramlist_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        paramlist_table['CREATEBY'] = 'MD_AUTOMATION'
        paramlist_table['CREATETOOL'] = 'AddSDI'
        paramlist_table['MODDT'] = today.strftime("%d-%b-%Y")
        paramlist_table['MODBY'] = 'MD_AUTOMATION'
        paramlist_table['MODTOOL'] = 'AddSDI'
        paramlist_table['VERSIONSTATUS'] = 'P'
        paramlist_table['S_INSTRUMENTTYPE'] = tm_frame_w['IntegratedInstrumentType']
        paramlist_table['S_INSTRUMENTMODEL'] = tm_frame_w['InstrumentModel']
        #paramlist_table['S_CANCELLABLEFLAG'] = tm_frame['Cancellable']
        paramlist_table['S_CANCELLABLEFLAG'] = 'Y'
        paramlist_table['S_INSTRUMENTMODEL'] = tm_frame_w['InstrumentModel']
        paramlist_table['ACTIVEFLAG'] = 'Y'
        paramlist_table['PARAMLISTID'] = paramlist_table['PARAMLISTID'].str.slice(0,40)
        paramlist_table['S_PARAMLISTTYPE'] = tm_frame_w['S_PARAMLISTTYPE']
        paramlist_table['MODIFIABLEFLAG'] = tm_frame_w['MODIFIABLEFLAG']
        paramlist_table['NOTES'] = tm_frame_w['WORKITEMID']
        if ('Category' in tm_frame_w.columns):
            paramlist_table['Category'] = tm_frame_w['Category']
            paramlist_table['CRDepartment'] = tm_frame_w['Department']

        paramlistitem_table['PARAMLISTID'] = tm_version + tm_frame['ParameterListID']
        paramlistitem_table['PARAMLISTVERSIONID'] = tm_frame['ParamListVersionID'].astype(int)
        paramlistitem_table['VARIANTID'] = tm_frame['PLVariant'].str.slice(0,40)
        paramlistitem_table['PARAMID'] = tm_frame['Parameter_Consumable_Instrument']
        paramlistitem_table['PARAMTYPE'] = tm_frame['ParameterType']
        paramlistitem_table['NUMREPLICATES'] = tm_frame['Replicates']
        paramlistitem_table['MANDATORYFLAG'] = tm_frame['Mandatory']
        paramlistitem_table['DISPLAYUNITS'] = tm_frame['Units']
        paramlistitem_table['DATATYPES'] = tm_frame['DataType']
        paramlistitem_table['DEFAULTVALUE'] = tm_frame['DefaultValue']
        #paramlistitem_table['DISPLAYUNITS'] = paramlistitem_table.DISPLAYUNITS.map( units_dict )
        #paramlistitem_table['DISPLAYFORMAT'] = '1'
        #PB EDIT 5-8 convert decimal place to int

        tm_frame.DecimalPlace = tm_frame.DecimalPlace.fillna('') # PB_EDIT 
        paramlistitem_table['ENTRYREFTYPEID'] = tm_frame['RefType']
        paramlistitem_table['CALCRULE'] = tm_frame['Calculation']
        #replace below 
        paramlistitem_table['USERSEQUENCE'] = tm_frame['ParamSequence']
        paramlistitem_table['AUDITSEQUENCE'] = 1
        paramlistitem_table['TRANSFORMDEFERFLAG'] = 'N'
        paramlistitem_table['MODDT'] = today.strftime("%d-%b-%Y")
        paramlistitem_table['MODBY'] = 'MD_AUTOMATION'
        paramlistitem_table['MODTOOL'] = 'AddSDI'
        paramlistitem_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        paramlistitem_table['CREATEBY'] = 'MD_AUTOMATION'
        paramlistitem_table['CREATETOOL'] = 'AddSDIDetail'
        paramlistitem_table['INSTRUMENTFIELDID'] = tm_frame['InstrumentFieldID']
        paramlistitem_table['REPORTFLAG'] = tm_frame['Reportable']
        paramlistitem_table['QCTRANSFERFLAG'] = 'N'
        paramlistitem_table['U_ADHOCSPEC'] = tm_frame['Reportable']
        paramlistitem_table['ENTRYSDCID'] = tm_frame['ENTRYSDCID']
        paramlistitem_table['EDITORSTYLEID'] = tm_frame['EDITORSTYLEID']

        paramlistitem_table = self.help.create_display_format(paramlistitem_table, tm_frame)
        paramlistitem_table = self.help.create_transform_rule(paramlistitem_table, tm_frame)
        paramlistitem_table.drop_duplicates(subset = ['PARAMLISTID', 'VARIANTID', 'PARAMLISTVERSIONID', 'PARAMID', 'PARAMTYPE'], keep = 'first', inplace = True)

        paramlistitem_table['PARAMLISTID'] = paramlistitem_table['PARAMLISTID'].str.slice(0,40)

        # Removing rows related Instruments or Reagents or Attributes from frame
        paramlistitem_table = paramlistitem_table.loc[(paramlistitem_table['DATATYPES'] != 'Reagent') & (paramlistitem_table['DATATYPES'] != 'Instrument') & (tm_frame['TMAttribute'] != 'Y')]
        
        param_table['PARAMID'] = tm_frame['Parameter_Consumable_Instrument']
        param_table['PARAMDESC'] = tm_frame['Parameter_Consumable_Instrument']
        param_table['DATATYPES'] = tm_frame['DataType']
        param_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        param_table['CREATEBY'] = 'MD_AUTOMATION'
        param_table['CREATETOOL'] = 'AddSDIDetail'
        param_table['MODDT'] = today.strftime("%d-%b-%Y")
        param_table['MODBY'] = 'MD_AUTOMATION'
        param_table['MODTOOL'] = 'AddSDI'
        param_table['ACTIVEFLAG'] = 'Y'
       
        # Removing rows related Instruments or Reagents or Attributes from frame
        param_table = param_table.loc[(param_table['DATATYPES'] != 'Reagent') & (param_table['DATATYPES'] != 'Instrument') & (tm_frame['TMAttribute'] != 'Y')]
        param_table = param_table.drop('DATATYPES', 1)

        #Trim spaces from dataframe
        workitem_table = help.cleanup_dataframe(workitem_table)
        workitemitem_table = help.cleanup_dataframe(workitemitem_table)
        param_table = help.cleanup_dataframe(param_table)
        paramlistitem_table = help.cleanup_dataframe(paramlistitem_table)
        paramlist_table = help.cleanup_dataframe(paramlist_table)

        # Set Necessary Columns to NaN
        param_table['USERSEQUENCE'] = ''
        paramlist_table['S_DEFAULTUSAGETIME'] = ''
        paramlist_table['MAXACTIVITYSIZE'] = ''
        paramlist_table['USERSEQUENCE'] = ''
        workitemitem_table['MAXACTIVITYSIZE'] = ''


        return workitem_table, workitemitem_table, paramlist_table, paramlistitem_table, param_table



    def instruments_stage(self,instrument_frame, help, test, site_info, key):

        #Not sure if I have to keep these modifications here (copied from previous block)
        #instrument_frame['TestMethodID']= instrument_frame['TestMethodID'].str.replace('&amp;', 'and') 
        #instrument_frame['TestMethodDesc']= instrument_frame['TestMethodDesc'].str.replace('&amp;', 'and')
        #instrument_frame['TestMethodID']= instrument_frame['TestMethodID'].str.replace('&', ' and ') 
        #instrument_frame['TestMethodDesc']= instrument_frame['TestMethodDesc'].str.replace('&', ' and ')
        
        # Define columns in frame
        instrument_frame_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMVERSIONID','INSTRUMENTCOUNT','INSTRUMENTTYPEID','MANDATORYFLAG','USERSEQUENCE','WORKITEMINSTRUMENTITEMID','WORKITEMITEMID','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        #Casting column types
        #instrument_frame_table['WORKITEMVERSIONID']= instrument_frame_table['WORKITEMVERSIONID'].astype(float)
        #instrument_frame_table['INSTRUMENTCOUNT']= instrument_frame_table['INSTRUMENTCOUNT'].astype(float)
        #instrument_frame_table['USERSEQUENCE']= instrument_frame_table['USERSEQUENCE'].astype(float)
        #instrument_frame_table['WORKITEMINSTRUMENTITEMID']= instrument_frame_table['WORKITEMINSTRUMENTITEMID'].astype(float)
        #instrument_frame_table['WORKITEMITEMID']= instrument_frame_table['WORKITEMITEMID'].astype(float)

        # Values assigment
        #instrument_frame_table['WORKITEMID']= instrument_frame['TestMethodID']
        instrument_frame_table['WORKITEMID']= (site_info.tm_version + instrument_frame['TestMethodID']).str.slice(0,40)
        instrument_frame_table['WORKITEMVERSIONID']= instrument_frame['TestMethodVersionID'].astype(int)
        print('The version in test method2', instrument_frame_table['WORKITEMVERSIONID'])
        instrument_frame_table['INSTRUMENTCOUNT']= instrument_frame['WII_INSTRUMENTCOUNT'] # replicates from tm_Frame
        #instrument_frame_table['INSTRUMENTCOUNT']= instrument_frame['wii_instrumentcount']
        instrument_frame_table['INSTRUMENTTYPEID']= instrument_frame['WII_INSTRUMENTTYPEID'] # param_consumable_instrument
        instrument_frame_table['MANDATORYFLAG']= instrument_frame['WII_MANDATORYFLAG'] 
        instrument_frame_table['USERSEQUENCE']= instrument_frame['WII_USERSEQUENCE'] # WII_WORKITEMINSTRUMENTITEMID
        instrument_frame_table['WORKITEMINSTRUMENTITEMID']= instrument_frame['WII_WORKITEMINSTRUMENTITEMID']
        instrument_frame_table['WORKITEMITEMID']= instrument_frame['WII_WORKITEMITEMID'] # same as before
        instrument_frame_table['CREATEBY']= 'MD_AUTOMATION'
        instrument_frame_table['CREATEDT']= today.strftime("%d-%b-%Y")
        instrument_frame_table['CREATETOOL']= 'AddSDI'
        instrument_frame_table['MODBY']= 'MD_AUTOMATION'
        instrument_frame_table['MODDT']= today.strftime("%d-%b-%Y")
        instrument_frame_table['MODTOOL']= 'AddSDI'

        #Trim spaces from dataframe
        instrument_frame_table = help.cleanup_dataframe(instrument_frame_table)
 
        return instrument_frame_table


    def template_instrument_stage(self,tm_frame,help):
        # Select only rown for "reagents"
        tm_frame = tm_frame.loc[tm_frame['DataType']=='Instrument']
        # new instruments and reagents added to a model method do not receive a PL Sequence
        tm_frame.loc[tm_frame['Model Method ID'] != '', 'PLSequence'] = ''

#May need to change the above for generic models or teko instruments will try to go to nexus.


        # Define columns in frame
        instrument_frame_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMVERSIONID','INSTRUMENTCOUNT','INSTRUMENTTYPEID','MANDATORYFLAG','USERSEQUENCE','WORKITEMINSTRUMENTITEMID','WORKITEMITEMID','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        # Values assigment
        instrument_frame_table['WORKITEMID'] = (self.site_info.tm_version + tm_frame['TestMethodID']).str.slice(0,40)
        instrument_frame_table['WORKITEMVERSIONID'] = tm_frame['TestMethodVersionID'].astype(int)
        print('The version in test method3', instrument_frame_table['WORKITEMVERSIONID'])
        instrument_frame_table['INSTRUMENTCOUNT'] = tm_frame['Replicates'].replace('', 1).astype(int) # replace blank values with 1
        instrument_frame_table['INSTRUMENTTYPEID'] = tm_frame['Parameter_Consumable_Instrument'] # param_consumable_instrument
        instrument_frame_table['MANDATORYFLAG'] = tm_frame['Mandatory']
        instrument_frame_table['WORKITEMITEMID'] = tm_frame['PLSequence']
        instrument_frame_table_tmp = help.assign_unique_id(tm_frame, 'TestMethodID', ['Parameter_Consumable_Instrument'], 'WORKITEMINSTRUMENTITEMID',1)
        instrument_frame_table['WORKITEMINSTRUMENTITEMID'] = instrument_frame_table_tmp.values
        instrument_frame_table['USERSEQUENCE'] = instrument_frame_table['WORKITEMINSTRUMENTITEMID']
        instrument_frame_table['WORKITEMINSTRUMENTITEMID'] = instrument_frame_table['WORKITEMINSTRUMENTITEMID'].astype(str).str.zfill(8) # instrument per testmethod
        instrument_frame_table['CREATEBY'] = 'MD_AUTOMATION'
        instrument_frame_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        instrument_frame_table['CREATETOOL'] = 'AddSDI'
        instrument_frame_table['MODBY'] = 'MD_AUTOMATION'
        instrument_frame_table['MODDT'] = today.strftime("%d-%b-%Y")
        instrument_frame_table['MODTOOL']= 'AddSDI'

        #Trim spaces from dataframe
        instrument_frame_table = help.cleanup_dataframe(instrument_frame_table)
        
        return instrument_frame_table


    def reagents_stage(self,reagent_frame, help, test, site_info, key):

        #Not sure if I have to keep these modifications here (copied from previous block)
        #reagent_frame['TestMethodID']= reagent_frame['TestMethodID'].str.replace('&amp;', 'and') 
        #reagent_frame['TestMethodDesc']= reagent_frame['TestMethodDesc'].str.replace('&amp;', 'and')
        #reagent_frame['TestMethodID']= reagent_frame['TestMethodID'].str.replace('&', ' and ') 
        #reagent_frame['TestMethodDesc']= reagent_frame['TestMethodDesc'].str.replace('&', ' and ')
        
        # Define columns in frame
        reagent_frame_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMVERSIONID','MANDATORYFLAG','REAGENTTYPEID','REAGENTTYPEITEMID','USERSEQUENCE','WORKITEMITEMID','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        # Values assigment
        reagent_frame_table['WORKITEMID']= (site_info.tm_version + reagent_frame['TestMethodID']).str.slice(0,40)
        reagent_frame_table['WORKITEMVERSIONID']= reagent_frame['TestMethodVersionID'].astype(int)
        print('The version in test method4', reagent_frame_table['WORKITEMVERSIONID'])
        reagent_frame_table['MANDATORYFLAG']= reagent_frame['WIR_MANDATORYFLAG']
        reagent_frame_table['REAGENTTYPEID']= reagent_frame['WIR_REAGENTTYPEID'] # param_consumable_instrument
        reagent_frame_table['REAGENTTYPEITEMID']= reagent_frame['WIR_REAGENTTYPEITEMID'] # autogenerate number of reagnets per test method
        reagent_frame_table['USERSEQUENCE']= reagent_frame['WIR_USERSEQUENCE'] # reagenttypeitemid
        reagent_frame_table['WORKITEMITEMID']= reagent_frame['WIR_WORKITEMITEMID'] # same as before
        reagent_frame_table['CREATEBY']= 'MD_AUTOMATION'
        reagent_frame_table['CREATEDT']= today.strftime("%d-%b-%Y")
        reagent_frame_table['CREATETOOL']= 'AddSDI'
        reagent_frame_table['MODBY']= 'MD_AUTOMATION'
        reagent_frame_table['MODDT']= today.strftime("%d-%b-%Y")
        reagent_frame_table['MODTOOL']= 'AddSDI'

        #Trim spaces from dataframe
        reagent_frame_table = help.cleanup_dataframe(reagent_frame_table)

        return reagent_frame_table



    def template_reagent_stage(self,tm_frame,help):
        # Select only rown for "reagents"
        tm_frame = tm_frame.loc[tm_frame['DataType']=='Reagent'] 
        # reagents added to model methods do not receive PLSequence
        tm_frame.loc[tm_frame['Model Method ID'] != '', 'PLSequence'] = ''
        # Define columns in frame
        reagent_frame_table = pd.DataFrame(columns = ['WORKITEMID','WORKITEMVERSIONID','MANDATORYFLAG','REAGENTTYPEID','REAGENTTYPEITEMID','USERSEQUENCE','WORKITEMITEMID','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        # Values assigment
        reagent_frame_table['WORKITEMID'] = (self.site_info.tm_version + tm_frame['TestMethodID']).str.slice(0,40)
        reagent_frame_table['WORKITEMVERSIONID'] = tm_frame['TestMethodVersionID'].astype(int)
        print('The version in test method5', reagent_frame_table['WORKITEMVERSIONID'])
        reagent_frame_table['MANDATORYFLAG'] = tm_frame['Mandatory'] 
        reagent_frame_table['REAGENTTYPEID'] = tm_frame['Parameter_Consumable_Instrument']
        reagent_frame_table_tmp = help.assign_unique_id(tm_frame, 'TestMethodID', ['Parameter_Consumable_Instrument'], 'REAGENTTYPEITEMID',1)
        reagent_frame_table['REAGENTTYPEITEMID'] = reagent_frame_table_tmp.values
        reagent_frame_table['USERSEQUENCE'] = reagent_frame_table['REAGENTTYPEITEMID']
        reagent_frame_table['REAGENTTYPEITEMID'] = reagent_frame_table['REAGENTTYPEITEMID'].astype(str).str.zfill(8)  #Pad current value with zeros
        reagent_frame_table['WORKITEMITEMID'] = reagent_frame_table['USERSEQUENCE']
        reagent_frame_table['CREATEBY'] = 'MD_AUTOMATION'
        reagent_frame_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        reagent_frame_table['CREATETOOL'] = 'AddSDI'
        reagent_frame_table['MODBY'] = 'MD_AUTOMATION'
        reagent_frame_table['MODDT'] = today.strftime("%d-%b-%Y")
        reagent_frame_table['MODTOOL'] = 'AddSDI'


        #Trim spaces from dataframe
        reagent_frame_table = help.cleanup_dataframe(reagent_frame_table)

        return reagent_frame_table




    def attributes_stage(self,attribute_frame, help, test, site_info, key):
        # stages attributes pulled from models
        
        # Define columns in frame
        attribute_frame_table = pd.DataFrame(columns = ['KEYID1','KEYID2', 'ATTRIBUTEID','ATTRIBUTEINSTANCE','ATTRIBUTESDCID','ATTRIBUTESOURCETYPE','CLOBVALUE','COPYDOWNCONTEXT','DATATYPE','EDITORSTYLEID','EDITREFTYPEID','EDITSDCID','HIDDENFLAG','INSTRUCTIONFLAG','INSTRUCTIONTEXT','MANDATORYFLAG','SDCID','SOURCEATTRIBUTEINSTANCE','SOURCESDCID','USERSEQUENCE','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        # Values assigment
        attribute_frame_table['KEYID1']= (site_info.tm_version + attribute_frame['TestMethodID']).str.slice(0,40)
        # assign version depending on type of attribute (paramlist vs test method)
        attribute_frame_table['KEYID2']= attribute_frame['TestMethodVersionID'].astype(int)
        print('The version in test method', attribute_frame_table['KEYID2'])
        # write over paramlist attributes with the paramlist version
        attribute_frame_table.loc[attribute_frame['SDA_SDCID'] == 'ParamList', 'KEYID2'] = attribute_frame[attribute_frame['SDA_SDCID'] == 'ParamList']['ParamListVersionID'].astype(int)
        attribute_frame_table['ATTRIBUTEID']= attribute_frame['SDA_ATTRIBUTEID']
        attribute_frame_table['ATTRIBUTEINSTANCE']= attribute_frame['SDA_ATTRIBUTEINSTANCE']
        attribute_frame_table['ATTRIBUTESDCID']= attribute_frame['SDA_ATTRIBUTESDCID']
        attribute_frame_table['ATTRIBUTESOURCETYPE']= attribute_frame['SDA_ATTRIBUTESOURCETYPE']
        attribute_frame_table['CLOBVALUE']= attribute_frame['SDA_CLOBVALUE']
        attribute_frame_table['COPYDOWNCONTEXT']= attribute_frame['SDA_COPYDOWNCONTEXT']
        attribute_frame_table['DATATYPE']= attribute_frame['SDA_DATATYPE']
        attribute_frame_table['EDITORSTYLEID']= attribute_frame['SDA_EDITORSTYLEID']
        attribute_frame_table['EDITREFTYPEID']= attribute_frame['SDA_EDITREFTYPEID']
        attribute_frame_table['EDITSDCID']= attribute_frame['SDA_EDITSDCID']
        attribute_frame_table['HIDDENFLAG']= attribute_frame['SDA_HIDDENFLAG']
        attribute_frame_table['INSTRUCTIONFLAG']= attribute_frame['SDA_INSTRUCTIONFLAG']
        attribute_frame_table['INSTRUCTIONTEXT']= attribute_frame['SDA_INSTRUCTIONTEXT']
        attribute_frame_table['MANDATORYFLAG']= attribute_frame['SDA_MANDATORYFLAG']
        attribute_frame_table['SDCID']= attribute_frame['SDA_SDCID']
        attribute_frame_table['SOURCEATTRIBUTEINSTANCE']= attribute_frame['SDA_SOURCEATTRIBUTEINSTANCE']
        attribute_frame_table['SOURCESDCID']= attribute_frame['SDA_SOURCESDCID']
        attribute_frame_table['USERSEQUENCE']= attribute_frame['SDA_USERSEQUENCE']
        attribute_frame_table['CREATEBY']= 'MD_AUTOMATION'
        attribute_frame_table['CREATEDT']= today.strftime("%d-%b-%Y")
        attribute_frame_table['CREATETOOL']= 'AddSDI'
        attribute_frame_table['MODBY']= 'MD_AUTOMATION'
        attribute_frame_table['MODDT']= today.strftime("%d-%b-%Y")
        attribute_frame_table['MODTOOL']= 'AddSDI'


        #Trim spaces from dataframe
        attribute_frame_table = help.cleanup_dataframe(attribute_frame_table)
 
        return attribute_frame_table


    def sdi_attributes_stage(self, tm_frame, help, test, site_info, key):
        #--------------------------------------------------------------------------- 
        # DESCRIPTION: reads a frame and creates SDI Attribute frame
        # INPUTS:
        #       tm_frame: test method dataframe
        # OUTPUTS:   
        #       sdi_attributes: dataframe containing load-ready SDI Attribute data
        # NOTES: 
        # REVISION HISTORY  
        # Name            Date         Reason                       Github Commit  
        # Matt Stoddard   21OCT2020    Created
        # Matt Stoddard   23OCT2020    Updates to DEFAULTTEXTVALUE  Removed leading numbers from DEFAULTTEXTVALUE
        #---------------------------------------------------------------------------
        # select only those rows to become workitem attributes
        tm_frame_tm_attributes = tm_frame[tm_frame['TMAttribute'] == 'Y']
        # instantiate attributes dataframes
        workitem_attributes = pd.DataFrame()
        paramlist_attributes = pd.DataFrame()

        # create dataframe of workitem attributes with unique transformations
        workitem_attributes['KEYID1'] = site_info.tm_version + tm_frame_tm_attributes['TestMethodID']
        workitem_attributes['KEYID2'] = tm_frame_tm_attributes['TestMethodVersionID'].astype(int)
        print('test case id', workitem_attributes['KEYID2'])
        workitem_attributes['SDCID'] = 'WorkItem'
        workitem_attributes['KEYID3'] = '(null)'
        workitem_attributes['ATTRIBUTEID'] = tm_frame_tm_attributes['Parameter_Consumable_Instrument']
        workitem_attributes['ATTRIBUTESDCID'] = 'SDIWorkItem'
        workitem_attributes['SOURCESDCID'] = 'WorkItem'
        workitem_attributes['DATATYPE'] = self.assign_datatype(tm_frame_tm_attributes)
        workitem_attributes['DEFAULTTEXTVALUE'] = tm_frame_tm_attributes['DefaultValue']
        workitem_attributes['DEFAULTNUMERICVALUE'] = tm_frame_tm_attributes['DefaultValue']
        workitem_attributes['MANDATORYFLAG'] = tm_frame_tm_attributes['Mandatory']
        workitem_attributes['USERSEQUENCE'] = help.assign_unique_id(workitem_attributes, 'KEYID1', ['ATTRIBUTEID'], 'USERSEQUENCE', 1).values
        workitem_attributes['EDITREFTYPEID'] = tm_frame_tm_attributes['RefType']

        # create dataframe of paramlist attributes with unique transformations
        # all parameter lists recieve a parameter list attribute
        paramlist_attributes['KEYID1'] = site_info.tm_version + tm_frame['ParameterListID']
        paramlist_attributes['KEYID2'] = tm_frame['ParamListVersionID'].astype(int)
        paramlist_attributes['SDCID'] = 'ParamList'
        paramlist_attributes['KEYID3'] = tm_frame['PLVariant']
        paramlist_attributes['ATTRIBUTEID'] = 'ReportGroupCOA'
        paramlist_attributes['ATTRIBUTESDCID'] = 'DataSet'
        paramlist_attributes['SOURCESDCID'] = 'ParamList'
        paramlist_attributes['DATATYPE'] = 'S'

        # Remove Compendia Prefixes and GCAS numbers from ParameterListID and assign to DEFAULTTEXTVALUE field
        paramlist_attributes['DEFAULTTEXTVALUE'] = tm_frame['ParameterListID'].replace(to_replace=site_info.comp_origin_list, value='', regex=True) 
        paramlist_attributes['DEFAULTTEXTVALUE'] = paramlist_attributes['DEFAULTTEXTVALUE'].replace(to_replace=r'\d{8}', value='', regex=True) 
        # find index of first space, if the DEFAULTTEXTVALUE has no space then it will choose the end
        # this trailing space is removed in the cleanup_dataframe function
        paramlist_attributes['spaceindex'] = (paramlist_attributes['DEFAULTTEXTVALUE'] + ' ').str.index(' ')

        for i, row in paramlist_attributes.iterrows(): # i represents the index of each row; second agrument ('row') is required for iterrows() function
            if paramlist_attributes['DEFAULTTEXTVALUE'][i][0].isdigit():
                stopindex = paramlist_attributes['spaceindex'][i]
                paramlist_attributes['DEFAULTTEXTVALUE'][i] = paramlist_attributes['DEFAULTTEXTVALUE'][i][0: 0:] + paramlist_attributes['DEFAULTTEXTVALUE'][i][stopindex + 1::]

        del paramlist_attributes['spaceindex']

        paramlist_attributes['DEFAULTNUMERICVALUE'] = ''
        paramlist_attributes['MANDATORYFLAG'] = 'Y'
        paramlist_attributes['USERSEQUENCE'] = '1'
        paramlist_attributes['EDITREFTYPEID'] = ''

        # filter to only reportable or performance options
        paramlist_attributes = paramlist_attributes[(paramlist_attributes['KEYID3'] == 'Reportable')]

        # append the two dataframes
        sdi_attributes = pd.concat([workitem_attributes, paramlist_attributes], ignore_index=True)
        # create attribute dataframe with shared transformations across workitems and parameter lists
        sdi_attributes['ATTRIBUTEINSTANCE'] = '1'
        sdi_attributes['ATTRIBUTESOURCETYPE'] = 'LinkDef'
        sdi_attributes['UPDATEABLEFLAG'] = 'Y'
        sdi_attributes['HIDDENFLAG'] = 'N'
        sdi_attributes['CREATEDT'] = today.strftime("%d-%b-%Y")
        sdi_attributes['CREATEBY'] = 'MD_AUTOMATION'
        sdi_attributes['CREATETOOL'] = 'AddSDIAttribute'
        sdi_attributes['MODDT'] = today.strftime("%d-%b-%Y")
        sdi_attributes['MODBY'] = 'MD_AUTOMATION'
        sdi_attributes['MODTOOL'] = 'AddSDIAttribute'
        sdi_attributes['INSTRUCTIONFLAG'] = 'R'
        # drop duplicates on unique ID fields
        sdi_attributes = sdi_attributes.drop_duplicates(subset=['SDCID', 'KEYID1', 'KEYID2', 'KEYID3', 'ATTRIBUTEID', 'ATTRIBUTESDCID', 'ATTRIBUTEINSTANCE'])
        # cleanup dataframe
        sdi_attributes = help.cleanup_dataframe(sdi_attributes)
        sdi_attributes = sdi_attributes.replace('', np.nan)

        return sdi_attributes

    def assign_datatype(self, tm_frame):
        # returns a series of datatypes from the tm_frame
        # where tm_frame datatype is = N or NC return 'N'
        # all else return 'S'
        output = tm_frame.DataType.replace(['N', 'NC'], 'N')
        output.loc[output != 'N'] = 'S'
        return output