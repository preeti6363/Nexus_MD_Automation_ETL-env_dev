from unittest.mock import MagicMock, Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from specifications.overview.nexus_repository import (
    NexusSpecificationsRepository,
    NexusSpecificationsRepositoryError,
)


def test_search_uses_parameterized_oracle_query_and_maps_a_page():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = [
        {
            'specid': '01057364_Common_All_9979',
            'specversionid': '3',
            'specdesc': 'Common specification',
            'u_referencekey': 'GCAS-123',
            'securitydepartment': None,
            'versionstatus': 'A',
            'total': 137,
        }
    ]
    repository = NexusSpecificationsRepository(engine)

    result = repository.search(
        spec_id='0105_%\\',
        spec_version='3',
        reference_key='reference_%\\',
        page=3,
        page_size=50,
    )

    assert result.specifications == [
        {
            'specid': '01057364_Common_All_9979',
            'specversionid': '3',
            'specdesc': 'Common specification',
            'u_referencekey': 'GCAS-123',
            'securitydepartment': None,
            'versionstatus': 'A',
        }
    ]
    assert result.total == 137
    statement, parameters = connection.execute.call_args.args
    assert 'ROW_NUMBER()' in str(statement)
    assert 'UPPER(u_referencekey)' in str(statement)
    assert (
        'FROM (SELECT COUNT(*) AS total FROM filtered_specs) filtered_total'
        in str(statement)
    )
    assert parameters == {
        'spec_id': r'0105\_\%\\',
        'spec_version': '3',
        'reference_key': r'reference\_\%\\',
        'first_row': 101,
        'last_row': 150,
    }


def test_search_returns_an_empty_page_when_oracle_returns_no_rows():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = []
    repository = NexusSpecificationsRepository(engine)

    result = repository.search('', '', '', page=1, page_size=50)

    assert result.specifications == []
    assert result.total == 0
    _, parameters = connection.execute.call_args.args
    assert parameters['reference_key'] is None


def test_search_preserves_total_for_a_page_beyond_the_last_result():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = [
        {
            'specid': None,
            'specversionid': None,
            'total': 137,
            'row_number': None,
        }
    ]
    repository = NexusSpecificationsRepository(engine)

    result = repository.search('', '', '', page=4, page_size=50)

    assert result.specifications == []
    assert result.total == 137


def test_search_maps_oracle_errors_to_repository_error():
    engine = Mock()
    engine.connect.side_effect = SQLAlchemyError('Oracle is unavailable.')
    repository = NexusSpecificationsRepository(engine)

    with pytest.raises(NexusSpecificationsRepositoryError):
        repository.search('', '', '', page=1, page_size=50)


def test_get_spec_usage_options_queries_active_values_in_display_order():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = [
        {'refvalueid': 'Product', 'refdisplayvalue': 'SAP Materials'},
        {'refvalueid': 'Sample', 'refdisplayvalue': None},
    ]
    repository = NexusSpecificationsRepository(engine)

    result = repository.get_spec_usage_options()

    assert result == [
        {'value': 'Product', 'label': 'SAP Materials'},
        {'value': 'Sample', 'label': None},
    ]
    statement = connection.execute.call_args.args[0]
    assert 'FROM refvalue' in str(statement)
    assert "reftypeid = 'SpecUse'" in str(statement)
    assert "activeflag <> 'N'" in str(statement)
    assert 'activeflag IS NULL' in str(statement)
    assert 'ORDER BY usersequence ASC NULLS LAST, refvalueid ASC' in str(statement)
    assert connection.execute.call_args.args == (statement,)


def test_get_spec_usage_options_returns_empty_list_when_no_active_values_exist():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = []
    repository = NexusSpecificationsRepository(engine)

    assert repository.get_spec_usage_options() == []


def test_get_spec_usage_options_maps_oracle_errors_to_repository_error():
    engine = Mock()
    engine.connect.side_effect = SQLAlchemyError('Oracle is unavailable.')
    repository = NexusSpecificationsRepository(engine)

    with pytest.raises(NexusSpecificationsRepositoryError):
        repository.get_spec_usage_options()


def test_get_reference_system_options_queries_active_values_in_display_order():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.all.return_value = [
        {'refvalueid': 'Enovia', 'refdisplayvalue': 'Enovia'},
        {
            'refvalueid': 'New Chapter',
            'refdisplayvalue': 'New Chapter',
        },
    ]
    repository = NexusSpecificationsRepository(engine)

    result = repository.get_reference_system_options()

    assert result == [
        {'value': 'Enovia', 'label': 'Enovia'},
        {'value': 'New Chapter', 'label': 'New Chapter'},
    ]
    statement = connection.execute.call_args.args[0]
    assert 'FROM refvalue' in str(statement)
    assert "reftypeid = 'ExternalReferenceSys'" in str(statement)
    assert "activeflag <> 'N'" in str(statement)
    assert 'activeflag IS NULL' in str(statement)
    assert 'ORDER BY usersequence ASC NULLS LAST, refvalueid ASC' in str(statement)
    assert connection.execute.call_args.args == (statement,)


def test_get_reference_system_options_maps_oracle_errors_to_repository_error():
    engine = Mock()
    engine.connect.side_effect = SQLAlchemyError('Oracle is unavailable.')
    repository = NexusSpecificationsRepository(engine)

    with pytest.raises(NexusSpecificationsRepositoryError):
        repository.get_reference_system_options()


def test_get_details_uses_parameterized_query_and_returns_one_specification():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    row = {
        'specid': '01075072_Common_All_B680',
        'specversionid': '1',
        'specdesc': 'Common specification',
        'versionstatus': 'A',
        'oosgeneratingflag': 'Y',
        'u_specpurpose': None,
        'specusetype': 'Product',
        'spec_usage_label': 'SAP Materials',
        'ruletypeflag': 'B',
        'defaultcondition': None,
        'versioneffectivedt': None,
        'versionapproveddt': None,
        'createdt': None,
        'createby': 'EB0579',
        'create_by_label': 'Katoch.pk Prateek',
        'moddt': None,
        'modby': 'CL3273',
        'mod_by_label': 'Lopezalequin.j Jameslly',
        'securitydepartment': 'B680',
        'u_referencesystem': 'Enovia',
        'u_referencekey': '01075072.010',
        'u_manufacturingstatus': None,
        'u_enoviapartpathkey': None,
        'restricted': 'N',
        'u_atsnumber': None,
        'u_atsexpirationdate': None,
    }
    connection.execute.return_value.mappings.return_value.one_or_none.return_value = row
    repository = NexusSpecificationsRepository(engine)

    result = repository.get_details('01075072_Common_All_B680', '1')

    assert result == row
    statement, parameters = connection.execute.call_args.args
    assert 'LEFT JOIN refvalue spec_use' in str(statement)
    assert 'LEFT JOIN sysuser created_by' in str(statement)
    assert 'FROM u_specmarket' in str(statement)
    assert parameters == {
        'spec_id': '01075072_Common_All_B680',
        'spec_version': '1',
    }


def test_get_details_returns_none_when_specification_is_missing():
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.mappings.return_value.one_or_none.return_value = None
    repository = NexusSpecificationsRepository(engine)

    assert repository.get_details('missing', '1') is None


def test_get_details_maps_oracle_errors_to_repository_error():
    engine = Mock()
    engine.connect.side_effect = SQLAlchemyError('Oracle is unavailable.')
    repository = NexusSpecificationsRepository(engine)

    with pytest.raises(NexusSpecificationsRepositoryError):
        repository.get_details('01075072_Common_All_B680', '1')
