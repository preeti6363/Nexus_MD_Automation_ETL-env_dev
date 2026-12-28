import pytest
import sys
import os
from unittest.mock import patch
import pandas as pd
from MDAutomation_ETL import helper_functions as helper_functions_module
from MDAutomation_ETL.helper_functions import helper_functions


class TestSpecIdMods:
    
    def setup_method(self):
        """Setup test fixtures before each test method."""
        self.helper = helper_functions()
    
    @pytest.mark.parametrize("application,test_group,product_gcas,sitecode,expected", [
        # RECONTROL REUSE scenarios - should always return AP regardless of test_group
        ("RECONTROL REUSE", "vendor", "PROD123", "SITE01", "PROD123_Common_AP_SITE01"),
        ("Process RECONTROL REUSE Testing", "bulk", "TEST_PROD", "LAB_SITE", "TEST_PROD_Common_AP_LAB_SITE"),
        
        # Valid test_group mappings
        ("Normal Application", "vendor", "PROD123", "SITE01", "PROD123_Common_VEND_SITE01"),
        ("Standard Process", "bulk", "PROD456", "SITE02", "PROD456_Common_BULK_SITE02"),
        ("QC Testing", "bulk as made", "PROD789", "SITE03", "PROD789_Common_BAM_SITE03"),
        ("Release Testing", "stability", "STAB_PROD", "QC_LAB", "STAB_PROD_Common_STAB_QC_LAB"),
        ("Manufacturing", "in process", "MFG_001", "PLANT_A", "MFG_001_Common_IP_PLANT_A"),
        ("Quality Control", "finished product standards", "QC_PROD", "LAB_B", "QC_PROD_Common_FPS_LAB_B"),
        
        # Invalid test_groups should return ALL
        ("Normal Application", "invalid_group", "PROD123", "SITE01", "PROD123_Common_ALL_SITE01"),
        ("Standard Process", "", "PROD456", "SITE02", "PROD456_Common_ALL_SITE02"),
        ("QC Testing", "nonexistent", "PROD789", "SITE03", "PROD789_Common_ALL_SITE03"),
        
        # Multi-word test groups
        ("Standard Process", "bulk as packed", "MULTI_001", "SITE_A", "MULTI_001_Common_BAP_SITE_A"),
        ("QC Process", "consumer level", "MULTI_002", "SITE_B", "MULTI_002_Common_CONSL_SITE_B"),
        ("Manufacturing", "customer level", "MULTI_003", "SITE_C", "MULTI_003_Common_CUSTL_SITE_C"),
        ("Process Control", "process controlled", "MULTI_004", "SITE_D", "MULTI_004_Common_PC_SITE_D"),
    ])
    def test_spec_id_mods_comprehensive(self, application, test_group, product_gcas, sitecode, expected):
        """Test spec_id_mods function with comprehensive parameter combinations."""
        result = self.helper.spec_id_mods(application, test_group, product_gcas, sitecode)
        assert result == expected


class TestProductVariantAutoPrintLabel:
    def setup_method(self):
        self.helper = helper_functions()

    def test_add_payload_maps_auto_print_label(self):
        keys = [
            'sdcid', 'keyid1', 'prodvariantdesc', 'prodvarianttype', 'prodvariantruleid',
            'samplingplanid', 'samplingplanversionid', 'currentstateid', 'productid',
            'manufactureraddressid', 'manufactureraddresstype', 'supplieraddressid',
            'supplieraddresstype', 'usersequence', 'productionsiteaddressid',
            'productionsiteaddresstype', 'u_revisionnumber', 'u_processnum',
            'u_autoreleaseflag', 'u_autoprintlabelflag', 'u_typeofwork', 'u_unitsid',
            'productversionid'
        ]
        row = [
            'PV-1', 'Description', 'SPEC1', 'Type', 'ManuallyAdjusted', 'SP-1', '1',
            'Unqualified', 'P-1', '', '', '00SUP1', 'Organization', 1, 'C104',
            'Organization', '001', 'P-1', 'Y', 'Y', 'GxP', 'Each', '1'
        ]

        payload = self.helper.prodvariant_addSDI_api_call([row], keys)[0]

        assert payload['u_autoprintlabelflag'] == 'Y'
        assert payload['u_provisionalflag'] == 'Y'

    def test_edit_payload_maps_auto_print_label(self):
        keys = [
            'sdcid', 'keyid1', 'samplingplanid', 'samplingplanversionid', 'u_typeofwork',
            'u_autoreleaseflag', 'u_autoprintlabelflag', 'productversionid'
        ]
        row = ['PV-1', 'SP-1', '1', 'SPEC1', 'GxP', 'Y', 'N', '1']

        payload = self.helper.prodvariant_editSDI_api_call([row], keys)[0]

        assert payload['u_autoprintlabelflag'] == 'N'


class TestSqlQueryUtility:

    def setup_method(self):
        self.helper = helper_functions()

    def test_sql_query_utility_without_params_wraps_sql_and_uses_empty_params(self):
        with patch.object(helper_functions_module, 'sa') as sa_mock, patch.object(
            helper_functions_module.pd, 'read_sql', return_value=pd.DataFrame({'col': [1]})
        ) as read_sql:
            conn = sa_mock.create_engine.return_value.connect.return_value
            bound_sql = sa_mock.text.return_value
            result = self.helper.sql_query_utility('SELECT 1 FROM DUAL')

        sa_mock.text.assert_called_once_with('SELECT 1 FROM DUAL')
        read_sql.assert_called_once_with(bound_sql, con=conn, params={})
        assert list(result.columns) == ['COL']

    def test_sql_query_utility_with_params_binds_named_parameters(self):
        with patch.object(helper_functions_module, 'sa') as sa_mock, patch.object(
            helper_functions_module.pd, 'read_sql', return_value=pd.DataFrame({'col': [1]})
        ) as read_sql:
            conn = sa_mock.create_engine.return_value.connect.return_value
            bound_sql = sa_mock.text.return_value
            self.helper.sql_query_utility(
                'SELECT :logon_name FROM DUAL', params={'logon_name': 'TestUser'}
            )

        sa_mock.text.assert_called_once_with('SELECT :logon_name FROM DUAL')
        read_sql.assert_called_once_with(bound_sql, con=conn, params={'logon_name': 'TestUser'})


class TestPickleFileNames:

    def setup_method(self):
        self.helper = helper_functions()

    @pytest.mark.parametrize('name_string', ['../outside', r'..\outside', '/tmp/outside', 'folder/file'])
    def test_pickle_file_methods_reject_path_components(self, name_string):
        with pytest.raises(ValueError, match='Invalid pickle file name'):
            self.helper.write_pickle_dataframe({}, name_string)

        with pytest.raises(ValueError, match='Invalid pickle file name'):
            self.helper.read_pickle_dataframe(name_string)
