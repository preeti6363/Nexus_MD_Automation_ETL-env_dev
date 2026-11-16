from unittest.mock import patch

from django.db.backends.oracle.base import DatabaseWrapper
from django.db.backends.oracle.utils import dsn as django_oracle_dsn
from mda_workflows.utils.db_utils import get_engine
from MDAutomation_ETL.MD_Load_Key import Credential


def test_service_name_credential_builds_service_name_dsn_and_url():
    credential = Credential(
        'oracle.example.com', '1524', 'NXSBQ_RW', None,
        'PG_MDAUTO[LV_RO_ALL]', 'password', '', use_service_name=True,
    )

    with patch('MDAutomation_ETL.MD_Load_Key.oracledb.makedsn', return_value='service-dsn') as makedsn:
        assert credential.get_dsn() == 'service-dsn'

    makedsn.assert_called_once_with('oracle.example.com', '1524', service_name='NXSBQ_RW')
    assert credential.get_engine().query == {'service_name': 'NXSBQ_RW'}


def test_default_credential_builds_sid_dsn_and_url():
    credential = Credential(
        'oracle.example.com', '1521', 'NXDB', None,
        'source_user', 'password', '',
    )

    with patch('MDAutomation_ETL.MD_Load_Key.oracledb.makedsn', return_value='sid-dsn') as makedsn:
        assert credential.get_dsn() == 'sid-dsn'

    makedsn.assert_called_once_with('oracle.example.com', '1521', sid='NXDB')
    assert credential.get_engine().query == {'sid': 'NXDB'}


def test_labvantage_engine_url_uses_service_name():
    with patch('mda_workflows.utils.db_utils.create_engine') as create_engine:
        get_engine('user', 'password', 'oracle.example.com', 1524, 'NXSBQ_RW')

    engine_url = create_engine.call_args.args[0]
    assert engine_url.query == {'service_name': 'NXSBQ_RW'}


def test_django_oracle_dsn_uses_easy_connect_service_name():
    connect_string = '//oracle.example.com:1524/NXSBQ_RW'

    assert DatabaseWrapper.vendor == 'oracle'
    assert django_oracle_dsn({'NAME': connect_string, 'HOST': '', 'PORT': ''}) == connect_string