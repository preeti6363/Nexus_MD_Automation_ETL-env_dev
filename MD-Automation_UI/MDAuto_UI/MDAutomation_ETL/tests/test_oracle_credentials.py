from unittest.mock import Mock, patch

import oracledb
from django.db.backends.oracle.base import DatabaseWrapper
from django.db.backends.oracle.utils import dsn as django_oracle_dsn
from sqlalchemy import create_engine as sqlalchemy_create_engine
from MDAuto_UI.settings.config import build_oracle_database_config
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


def test_legacy_sid_engine_uses_full_oracle_connect_descriptor():
    credential = Credential(
        'oracle.example.com', '1521', 'NXDB', None,
        'source_user', 'password', '',
    )

    with patch(
        'MDAutomation_ETL.MD_Load_Key.oracledb.makedsn',
        return_value='(DESCRIPTION=(CONNECT_DATA=(SID=NXDB)))',
    ) as makedsn:
        engine_url = credential.get_engine()

    makedsn.assert_called_once_with('oracle.example.com', 1521, sid='NXDB')
    assert engine_url.host == '(DESCRIPTION=(CONNECT_DATA=(SID=NXDB)))'
    assert engine_url.port is None
    assert not engine_url.query


def test_set_current_schema_uses_sqlalchemy_connection_api():
    credential = Credential('oracle.example.com', '1524', 'NXSBQ_RW', None, 'user', 'password', '')
    connection = Mock(spec=['exec_driver_sql'])

    credential.set_current_schema(connection)

    connection.exec_driver_sql.assert_called_once_with(
        'ALTER SESSION SET CURRENT_SCHEMA = LV_SENSORY_PROD'
    )


def test_set_current_schema_uses_dbapi_cursor():
    credential = Credential('oracle.example.com', '1524', 'NXSBQ_RW', None, 'user', 'password', '')
    cursor = Mock()
    connection = Mock(spec=['cursor'])
    connection.cursor.return_value = cursor

    credential.set_current_schema(connection)

    cursor.execute.assert_called_once_with('ALTER SESSION SET CURRENT_SCHEMA = LV_SENSORY_PROD')
    cursor.close.assert_called_once_with()


def test_labvantage_engine_url_uses_service_name():
    with patch('mda_workflows.utils.db_utils.create_engine') as create_engine:
        get_engine(
            'user', 'password', 'oracle.example.com', 1524,
            service_name='NXSBQ_RW',
        )

    engine_url = create_engine.call_args.args[0]
    assert engine_url.query == {'service_name': 'NXSBQ_RW'}
    connect_args = sqlalchemy_create_engine(engine_url).dialect.create_connect_args(engine_url)[1]
    assert connect_args['dsn'] == oracledb.makedsn(
        'oracle.example.com', 1524, service_name='NXSBQ_RW',
    )


def test_legacy_engine_sid_argument_remains_sid_based():
    with patch('mda_workflows.utils.db_utils.create_engine') as create_engine:
        get_engine('user', 'password', 'oracle.example.com', 1524, sid='NXDB')

    engine_url = create_engine.call_args.args[0]
    connect_args = sqlalchemy_create_engine(engine_url).dialect.create_connect_args(engine_url)[1]
    assert connect_args['dsn'] == oracledb.makedsn('oracle.example.com', 1524, sid='NXDB')
    assert 'sid' not in connect_args


def test_legacy_engine_positional_sid_remains_supported():
    with patch('mda_workflows.utils.db_utils.create_engine') as create_engine:
        get_engine('user', 'password', 'oracle.example.com', 1521, 'NXDB')

    engine_url = create_engine.call_args.args[0]
    connect_args = sqlalchemy_create_engine(engine_url).dialect.create_connect_args(engine_url)[1]
    assert connect_args['dsn'] == oracledb.makedsn('oracle.example.com', 1521, sid='NXDB')


def test_service_name_takes_precedence_over_sid():
    with patch('mda_workflows.utils.db_utils.create_engine') as create_engine:
        get_engine('user', 'password', 'oracle.example.com', '1524', sid='NXDB', service_name='NXSERVICE')

    engine_url = create_engine.call_args.args[0]
    connect_args = sqlalchemy_create_engine(engine_url).dialect.create_connect_args(engine_url)[1]
    assert connect_args['dsn'] == oracledb.makedsn('oracle.example.com', 1524, service_name='NXSERVICE')


def test_django_oracle_dsn_uses_easy_connect_service_name():
    database_config = build_oracle_database_config({
        'server': 'oracle.example.com',
        'port': '1524',
        'service_name': 'NXSBQ_RW',
    })

    assert DatabaseWrapper.vendor == 'oracle'
    assert django_oracle_dsn(database_config) == '//oracle.example.com:1524/NXSBQ_RW'


def test_django_oracle_configuration_falls_back_to_legacy_sid():
    assert build_oracle_database_config({
        'server': 'oracle.example.com',
        'port': '1521',
        'sid': 'NXDB',
    }) == {
        'NAME': 'NXDB',
        'HOST': 'oracle.example.com',
        'PORT': '1521',
    }