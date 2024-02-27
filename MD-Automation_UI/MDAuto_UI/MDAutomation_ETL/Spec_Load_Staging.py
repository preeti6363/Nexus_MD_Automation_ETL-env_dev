import pandas as pd
import numpy as np
from datetime import date
today = date.today()

class Spec_Load_Staging():
    def __init__(self, help, site_info, key):
        self.help = help
        #self.test = test
        self.site_info = site_info
        self.key = key

    def spec_stage(self, spec_frame, units_dict, spec_version, help, site_info, key):
        #PB_EDIT SPECTABLE
        spec_table = pd.DataFrame(columns = ['SPECID',
        'SPECVERSIONID',
        'SPECDESC',
        'SPECOPTIONS',
        'NOTES',
        'AUDITSEQUENCE',
        'TEMPLATEFLAG',
        'CREATEDT',
        'CREATEBY',
        'CREATETOOL',
        'MODDT',
        'MODBY',
        'MODTOOL',
        'VERSIONSTATUS',
        'RULETYPEFLAG',
        'SPECTYPEFLAG',
        'ACTIVEFLAG',
        'EMBEDDEDFLAG',
        'DEFAULTCONDITION',
        'VERSIONAPPROVEDDT',
        'VERSIONEFFECTIVEDT',
        'SECURITYUSER',
        'SECURITYDEPARTMENT',
        'SPECUSEADDRESSID',
        'SPECUSEADDRESSTYPE',
        'SPECUSETYPE',
        'OOSGENERATINGFLAG',
        'U_REFERENCESYSTEM',
        'U_REFERENCEKEY'
        ])

        spec_table['SPECID'] =  spec_version + spec_frame['SpecID']
        spec_table['SPECVERSIONID'] = spec_frame['SpecVersion']
        spec_table['SPECDESC'] =  spec_frame['SpecDescription']
        spec_table['AUDITSEQUENCE'] = 1
        spec_table['TEMPLATEFLAG'] ='N'
        spec_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        spec_table['CREATEBY'] = 'MD_AUTOMATION'
        spec_table['CREATETOOL'] = 'AddSDI'
        spec_table['MODDT'] = today.strftime("%d-%b-%Y")
        spec_table['MODBY'] = 'MD_AUTOMATION'
        spec_table['MODTOOL'] = 'AddSDI'
        spec_table['VERSIONSTATUS'] = spec_frame['versionstatus']
        spec_table['RULETYPEFLAG'] ='B'
        spec_table['SPECTYPEFLAG'] ='S'
        spec_table['ACTIVEFLAG'] ='Y'
        spec_table['SPECUSETYPE'] ='Product'        
        spec_table['SECURITYUSER'] ='lv_admin1'
        spec_table['SECURITYDEPARTMENT'] = spec_frame['SiteCode'] #still doesn't work TODO find transformations in middle and populate this value
        #ask vinith hard coded in^
        spec_table['OOSGENERATINGFLAG'] = 'Y'
        spec_table['U_REFERENCESYSTEM'] =  'Enovia'
        spec_table['U_REFERENCEKEY'] =  spec_frame['RefKey']
        
        #PB_EDIT SPECLIMITTYPE
        speclimittype_table = pd.DataFrame(columns = ['SPECID',
        'SPECVERSIONID',
        'LIMITTYPESEQUENCE',
        'LIMITTYPEID',
        'CONDITION',
        'OPERATOR1DEFAULT',
        'OPERATOR2DEFAULT',
        'OPERATOR1DISPLAY',
        'OPERATOR2DISPLAY',
        'VALUE1DISPLAY',
        'VALUE2DISPLAY',
        'SEPARATORDISPLAY',
        'USERSEQUENCE',
        'MODDT',
        'MODBY',
        'MODTOOL',
        'TRACELOGID',
        'CREATEDT',
        'AUDITSEQUENCE',
        'CREATEBY',
        'CREATETOOL'
        ])


        speclimittype_table['SPECID'] =  spec_version + spec_frame['SpecID']
        speclimittype_table['SPECVERSIONID'] =spec_frame['SpecVersion']
        speclimittype_table['LIMITTYPESEQUENCE'] =1
        speclimittype_table['LIMITTYPEID'] ='LowerSpecLimit'
        speclimittype_table['CONDITION'] = 'Fail'
        speclimittype_table['OPERATOR1DISPLAY'] = 'V'
        speclimittype_table['OPERATOR2DISPLAY'] = 'V'
        speclimittype_table['VALUE1DISPLAY'] = 'V'
        speclimittype_table['VALUE2DISPLAY'] = 'V'
        speclimittype_table['SEPARATORDISPLAY'] = 'V'
        speclimittype_table['USERSEQUENCE'] =1
        speclimittype_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        speclimittype_table['CREATEBY'] = 'MD_AUTOMATION'
        speclimittype_table['CREATETOOL'] = 'AddSDI'
        speclimittype_table['MODDT'] = today.strftime("%d-%b-%Y")
        speclimittype_table['MODBY'] = 'MD_AUTOMATION'
        speclimittype_table['MODTOOL'] = 'AddSDI'
        speclimittype_table['AUDITSEQUENCE'] =1


        #SPECLIMITTYPE HELPER EXECUTION
        speclimittype_table = help.speclimittype_helper(speclimittype_table)

        #SPECRULE TABLE
        specrule_table = pd.DataFrame(columns = ['SPECID',
        'SPECVERSIONID',
        'RULENO',
        'RULEDEF',
        'MODDT',
        'MODBY',
        'MODTOOL',
        'CREATEDT',
        'CREATEBY',
        'CREATETOOL',
        'AUDITSEQUENCE',
        ])


        specrule_table['SPECID'] = spec_version + spec_frame['SpecID']
        specrule_table['SPECVERSIONID'] = spec_frame['SpecVersion']
        specrule_table['RULENO'] = 1
        specrule_table['RULEDEF'] = 'Fail;Fail'
        specrule_table['MODDT'] = today.strftime("%d-%b-%Y")
        specrule_table['MODBY'] = 'MD_AUTOMATION'
        specrule_table['MODTOOL'] = 'AddSDI'
        specrule_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        specrule_table['CREATEBY'] = 'MD_AUTOMATION'
        specrule_table['CREATETOOL'] = 'AddSDI'
        specrule_table['AUDITSEQUENCE'] = 1

        #PB EDIT SPECRULETEST HELPER EXECUTION
        specrule_table = help.specrule_helper(specrule_table)

        #SPECPARAMITEMS TABLE
        specparamitems_table = pd.DataFrame(columns = ['SPECID',
        'SPECVERSIONID',
        'PARAMLISTID',
        'PARAMLISTVERSIONID',
        'VARIANTID',
        'PARAMID',
        'PARAMTYPE',
        'UNITSID',
        'ALLOWANYPARAMLISTFLAG',
        'DATATYPES',
        'ENTRYSDCID',
        'ENTRYREFTYPEID',
        'USERSEQUENCE',
        'AUDITSEQUENCE',
        'DISPLAYFORMAT',
        'REPORTFLAG',
        'TRANSFORMRULE',
        'LIMITLABEL',
        'LIMITTYPERULE',
        'MODDT',
        'MODBY',
        'MODTOOL',
        'CREATEDT',
        'CREATEBY',
        'CREATETOOL',
        ])

        
        specparamitems_table['SPECID'] = spec_version + spec_frame['SpecID']
        specparamitems_table['SPECVERSIONID'] = spec_frame['SpecVersion']

        specparamitems_table['PARAMLISTID'] = spec_frame['ParameterListID']
        # only add the prefix if the spec is not a match in the system 
        specparamitems_table.loc[spec_frame['match_bool'] != 'T', 'PARAMLISTID'] = spec_version + specparamitems_table['PARAMLISTID'] 

        #paramlistitem_table['PARAMLISTID'] = param_version + tm_frame['ParameterListID'] has to equal
        specparamitems_table['PARAMLISTID'] = specparamitems_table['PARAMLISTID'].str.replace('&amp;', 'and') 
        specparamitems_table['PARAMLISTID'] = specparamitems_table['PARAMLISTID'].str.slice(0,40)
        #Order frame by PARAMLISTID
        specparamitems_table = specparamitems_table.sort_values(by=['PARAMLISTID'])

        specparamitems_table['PARAMLISTVERSIONID'] = spec_frame['ParamListVersionID'].astype(int)
        specparamitems_table['VARIANTID'] = spec_frame['VariantID'].str.slice(0,40)
        specparamitems_table['PARAMID'] = spec_frame['ParameterID']
        specparamitems_table['PARAMTYPE'] = spec_frame['ParameterType']
        specparamitems_table['DATATYPES'] = spec_frame['DataTypes'] 
        specparamitems_table['ENTRYREFTYPEID'] = spec_frame['RefType'] 
        specparamitems_table['USERSEQUENCE'] =  spec_frame.index   # current PLACEHOLDER   Index for time being can switch after ordered on paramlistid TODO Autogenerated number that lists the order of the spec items
        specparamitems_table['AUDITSEQUENCE'] = 1
        specparamitems_table['REPORTFLAG'] = 'Y'
        specparamitems_table['LIMITLABEL'] = spec_frame['LimitLabel']
        specparamitems_table['MODDT'] = today.strftime("%d-%b-%Y")
        specparamitems_table['MODBY'] = 'MD_AUTOMATION'
        specparamitems_table['MODTOOL'] = 'AddSDI'
        specparamitems_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        specparamitems_table['CREATEBY'] = 'MD_AUTOMATION'
        specparamitems_table['CREATETOOL'] = 'AddSDI'
        specparamitems_table['ALLOWANYPARAMLISTFLAG'] = 'V'
        specparamitems_table['UNITSID'] = spec_frame.Units.map( units_dict )

        spec_frame.DecimalPlace = spec_frame.DecimalPlace.fillna('')
        specparamitems_table = self.help.create_display_format(specparamitems_table, spec_frame)
        specparamitems_table = self.help.create_transform_rule(specparamitems_table, spec_frame)
        # drop duplicates on all rows except for user sequence
        specparamitems_table = specparamitems_table.drop_duplicates(subset = specparamitems_table.columns.difference(['USERSEQUENCE', 'DISPLAYFORMAT', 'TRANSFORMRULE']))

        #SPEC PARAM ITEMS SCRIPT writes over for null operator N's P_B EDIT 5-7
        blankFrame = spec_frame[(spec_frame['DataTypes'] == 'N') & (spec_frame['UpOperatorPass'] == '') & (spec_frame['LowOperatorPass'] == '')]
        specparamitems_table['LIMITLABEL'] = blankFrame['Parent_ReleaseCriteria'].combine_first(specparamitems_table['LIMITLABEL']) 


        #SPECPARAMLIMITS TABLE
        specparamlimits_table = pd.DataFrame(columns = ['SPECID',
        'SPECVERSIONID',
        'PARAMLISTID',
        'PARAMLISTVERSIONID',
        'VARIANTID',
        'PARAMID',
        'PARAMTYPE',
        'LIMITTYPESEQUENCE',
        'OPERATOR1',
        'OPERATOR2',
        'VALUE1',
        'VALUE2',
        'DATATYPES',
        'AUDITSEQUENCE',
        'MODDT',
        'MODBY',
        'MODTOOL',
        'CREATEDT',
        'CREATEBY',
        'CREATETOOL',
        'LowOperatorPass',
        'LowSpecLimitPass',
        'UpOperatorPass',
        'UpSpecLimitPass',
        'TargetValue',
        'InSpecRefTypeValue'

        ])

        specparamlimits_table['SPECID'] = spec_version + spec_frame['SpecID']
        specparamlimits_table['SPECVERSIONID'] = spec_frame['SpecVersion']

        specparamlimits_table['PARAMLISTID'] = spec_frame['ParameterListID']
        # only add the prefix if the spec is not a match in the system 
        specparamlimits_table.loc[spec_frame['match_bool'] != 'T', 'PARAMLISTID'] = spec_version + specparamlimits_table['PARAMLISTID'] 

        specparamlimits_table['PARAMLISTID'] = specparamlimits_table['PARAMLISTID'].str.replace('&amp;', 'and') #PB_EDIT 5-8
        specparamlimits_table['PARAMLISTID'] = specparamlimits_table['PARAMLISTID'].str.slice(0,40)
        specparamlimits_table['PARAMLISTVERSIONID'] = spec_frame['ParamListVersionID']
        specparamlimits_table['VARIANTID'] = spec_frame['VariantID'].str.slice(0,40)
        specparamlimits_table['PARAMID'] = spec_frame['ParameterID']
        specparamlimits_table['PARAMTYPE'] = spec_frame['ParameterType']
        specparamlimits_table['DATATYPES'] = spec_frame['DataTypes']
        specparamlimits_table['AUDITSEQUENCE'] = 1
        specparamlimits_table['MODDT'] = today.strftime("%d-%b-%Y")
        specparamlimits_table['MODBY'] = 'MD_AUTOMATION'
        specparamlimits_table['MODTOOL'] = 'AddSDI'
        specparamlimits_table['CREATEDT'] = today.strftime("%d-%b-%Y")
        specparamlimits_table['CREATEBY'] = 'MD_AUTOMATION'
        specparamlimits_table['CREATETOOL'] = 'AddSDI'
        #PB_EDIT Temporary Columns
        specparamlimits_table['LowOperatorPass'] = spec_frame['LowOperatorPass']
        specparamlimits_table['LowSpecLimitPass'] = spec_frame['LowSpecLimitPass']
        specparamlimits_table['UpOperatorPass'] = spec_frame['UpOperatorPass']
        specparamlimits_table['UpSpecLimitPass'] = spec_frame['UpSpecLimitPass']
        specparamlimits_table['UpOperatorAlert'] = spec_frame['UpOperatorAlert']
        specparamlimits_table['LowOperatorAlert'] = spec_frame['LowOperatorAlert'] 
        specparamlimits_table['LowRoutineAlert'] = spec_frame['LowRoutineAlert']  
        specparamlimits_table['UpRoutineAlert'] = spec_frame['UpRoutineAlert']         
        specparamlimits_table['TargetValue'] = spec_frame['TargetValue']
        specparamlimits_table['LowTargetValue'] = spec_frame['LowTargetValue']
        specparamlimits_table['UpTargetValue'] = spec_frame['UpTargetValue']
        specparamlimits_table['InSpecRefTypeValue'] = spec_frame['InSpecRefTypeValue']
        specparamlimits_table['Units'] = spec_frame['Units']
        specparamlimits_table['ENOV_DATATYPES'] = spec_frame['ENOV_DATATYPES']
        #PB EDIT SPECPARAMLIMITS HELPER EXECUTION
        specparamlimits_table = help.specparamlimits_helper(specparamlimits_table)

        #Trim spaces from dataframe
        spec_table = help.cleanup_dataframe(spec_table)
        specrule_table = help.cleanup_dataframe(specrule_table)
        specparamitems_table = help.cleanup_dataframe(specparamitems_table)
        specparamlimits_table = help.cleanup_dataframe(specparamlimits_table)
        speclimittype_table = help.cleanup_dataframe(speclimittype_table)
        specparamlimits_table = specparamlimits_table.drop(columns = ['ENOV_DATATYPES'])

        return spec_table, specrule_table, specparamitems_table, specparamlimits_table, speclimittype_table
        

    def param_limit_stage(self,param_limit_frame, help, site_info, key):
        # Define columns in frame
        param_limits_table = pd.DataFrame(columns = ['PARAMLISTID','VARIANTID','PARAMLISTVERSIONID','PARAMTYPE','LIMITFAILEDACTIONID','LIMITTYPEID','MANAGEDFLAG','OPERATOR','PARAMID','UNITSID','USERSEQUENCE','CREATEBY','CREATEDT','CREATETOOL','MODBY','MODDT','MODTOOL'])

        # Values assigment
        param_limits_table['PARAMLISTID']= (site_info.tm_version + param_limit_frame['ParameterListID']).str.slice(0,40)
        param_limits_table['PARAMLISTVERSIONID']= param_limit_frame['ParamListVersionID'].astype(int)
        param_limits_table['VARIANTID']= param_limit_frame['VARIANTID']
        param_limits_table['PARAMID']= param_limit_frame['PARAMID']
        param_limits_table['PARAMTYPE']= param_limit_frame['PLL_PARAMTYPE']
        param_limits_table['LIMITFAILEDACTIONID']= param_limit_frame['PLL_LIMITFAILEDACTIONID']
        param_limits_table['LIMITTYPEID']= param_limit_frame['PLL_LIMITTYPEID']
        param_limits_table['MANAGEDFLAG']= param_limit_frame['PLL_MANAGEDFLAG']
        param_limits_table['OPERATOR']= param_limit_frame['PLL_OPERATOR']
        param_limits_table['PARAMID']= param_limit_frame['PLL_PARAMID']
        param_limits_table['UNITSID']= param_limit_frame['PLL_UNITSID']
        param_limits_table['VALUE1']= param_limit_frame['VALUE1']
        param_limits_table['VALUE2']= param_limit_frame['VALUE2']
        param_limits_table['USERSEQUENCE']= param_limit_frame['PLL_USERSEQUENCE']
        param_limits_table['CREATEBY']= 'MD_AUTOMATION'
        param_limits_table['CREATEDT']= today.strftime("%d-%b-%Y")
        param_limits_table['CREATETOOL']= 'AddSDI'
        param_limits_table['MODBY']= 'MD_AUTOMATION'
        param_limits_table['MODDT']= today.strftime("%d-%b-%Y")
        param_limits_table['MODTOOL']= 'AddSDI'

        #Trim spaces from dataframe
        param_limits_table = help.cleanup_dataframe(param_limits_table)
 
        return param_limits_table

