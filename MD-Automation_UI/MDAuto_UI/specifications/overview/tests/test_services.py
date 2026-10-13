from datetime import datetime, timezone
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import pytest
from django.test import override_settings

from specifications.overview.nexus_gateway import (
    NexusSpecificationVersion,
    NexusSpecificationVersionError,
    NexusSpecificationVersionGateway,
)
from specifications.overview.nexus_repository import (
    NexusSecurityDepartmentsPage,
    NexusSpecificationsPage,
    NexusSpecificationsRepositoryError,
)
from specifications.overview.services import (
    NonexistentNexusSpecificationDateError,
    SecurityDepartmentSearchService,
    SpecificationDetailsService,
    SpecificationEditOptionsService,
    SpecificationSearchService,
    SpecificationVersionService,
)


def test_search_specifications_maps_a_repository_page_to_the_frontend_contract():
    repository = Mock()
    repository.search.return_value = NexusSpecificationsPage(
        specifications=[
            {
                'specid': '01057364_Common_All_9979',
                'specversionid': '3',
                'specdesc': 'Common specification',
                'u_referencekey': None,
                'securitydepartment': None,
                'versionstatus': 'A',
            }
        ],
        total=137,
    )
    service = SpecificationSearchService(repository)

    result = service.search_specifications('', '', '', page=3, page_size=50)

    assert result == {
        'specifications': [
            {
                'spec_id': '01057364_Common_All_9979',
                'spec_version': '3',
                'spec_description': 'Common specification',
                'reference_key': None,
                'security_department': None,
                'spec_version_status': 'A',
            }
        ],
        'page': 3,
        'page_size': 50,
        'total': 137,
        'total_pages': 3,
    }
    repository.search.assert_called_once_with(
        spec_id='',
        spec_version='',
        reference_key='',
        page=3,
        page_size=50,
    )


def test_search_security_departments_maps_a_repository_page_to_the_contract():
    repository = Mock()
    repository.search_security_departments.return_value = (
        NexusSecurityDepartmentsPage(
            departments=[
                {
                    'departmentid': '0007',
                    'departmentdesc': 'DIMENSIONAL MDSE INC-WHRTN-PGM',
                },
                {
                    'departmentid': '0011',
                    'departmentdesc': None,
                },
            ],
            total=137,
        )
    )
    service = SecurityDepartmentSearchService(repository)

    result = service.search_security_departments(
        search='plant',
        offset=40,
        limit=40,
    )

    assert result == {
        'items': [
            {
                'department_id': '0007',
                'department_description': 'DIMENSIONAL MDSE INC-WHRTN-PGM',
            },
            {
                'department_id': '0011',
                'department_description': None,
            },
        ],
        'total': 137,
        'offset': 40,
        'limit': 40,
    }
    repository.search_security_departments.assert_called_once_with(
        search='plant',
        offset=40,
        limit=40,
    )


def test_get_edit_options_combines_canonical_static_options_and_spec_usage():
    repository = Mock()
    repository.get_spec_usage_options.return_value = [
        {'value': 'Product', 'label': 'SAP Materials'},
        {'value': 'Sample', 'label': 'Sample'},
    ]
    repository.get_reference_system_options.return_value = [
        {'value': 'Enovia', 'label': 'Enovia'},
        {'value': 'New Chapter', 'label': 'New Chapter'},
    ]
    repository.get_default_condition_options.return_value = [
        {'value': 'Ambient', 'label': 'Ambient'},
        {'value': 'Refrigerated', 'label': 'Refrigerated'},
    ]

    result = SpecificationEditOptionsService(repository).get_edit_options()

    assert result == {
        'spec_version_status': [
            {'value': 'P', 'label': 'Provisional'},
            {'value': 'C', 'label': 'Current'},
            {'value': 'A', 'label': 'Active'},
            {'value': 'E', 'label': 'Expired'},
            {'value': 'X', 'label': 'Expired'},
        ],
        'rule_type': [
            {'value': 'S', 'label': 'Structured'},
            {'value': 'B', 'label': 'Banded'},
            {'value': 'C', 'label': 'Custom'},
            {'value': 'E', 'label': 'Expression (unsupported)'},
        ],
        'spec_usage': [
            {'value': 'Product', 'label': 'SAP Materials'},
            {'value': 'Sample', 'label': 'Sample'},
        ],
        'reference_system': [
            {'value': 'Enovia', 'label': 'Enovia'},
            {'value': 'New Chapter', 'label': 'New Chapter'},
        ],
        'default_condition': [
            {'value': 'Ambient', 'label': 'Ambient'},
            {'value': 'Refrigerated', 'label': 'Refrigerated'},
        ],
    }
    repository.get_spec_usage_options.assert_called_once_with()
    repository.get_reference_system_options.assert_called_once_with()
    repository.get_default_condition_options.assert_called_once_with()


def test_get_edit_options_keeps_static_options_when_spec_usage_is_empty():
    repository = Mock()
    repository.get_spec_usage_options.return_value = []
    repository.get_reference_system_options.return_value = []
    repository.get_default_condition_options.return_value = []

    result = SpecificationEditOptionsService(repository).get_edit_options()

    assert result['spec_usage'] == []
    assert result['reference_system'] == []
    assert result['default_condition'] == []
    assert result['spec_version_status']
    assert result['rule_type']


def _details_with_dates(**date_overrides):
    details = {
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
        'security_department_description': 'Prague Lab',
        'u_referencesystem': 'Enovia',
        'u_referencekey': '01075072.010',
        'u_manufacturingstatus': None,
        'u_enoviapartpathkey': None,
        'restricted': 'N',
        'u_atsnumber': None,
        'u_atsexpirationdate': None,
    }
    details.update(date_overrides)
    return details


def test_get_specification_details_maps_labels_and_flags_to_the_api_contract():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(2026, 9, 15, 9, 12),
    )
    service = SpecificationDetailsService(repository)

    result = service.get_specification_details('01075072_Common_All_B680', '1')

    assert result == {
        'specification': {
            'spec_id': '01075072_Common_All_B680',
            'spec_version': '1',
            'spec_description': 'Common specification',
            'spec_version_status': {'value': 'A', 'label': 'Active'},
            'oos_generating': True,
            'spec_purpose': None,
            'spec_usage': {'value': 'Product', 'label': 'SAP Materials'},
            'rule_type': {'value': 'B', 'label': 'Banded'},
            'default_condition': None,
            'effective_date': None,
            'approval_date': None,
            'create_date': '2026-09-15T13:12:00Z',
            'create_by': {'value': 'EB0579', 'label': 'Katoch.pk Prateek'},
            'mod_date': None,
            'mod_by': {'value': 'CL3273', 'label': 'Lopezalequin.j Jameslly'},
            'security_department': 'B680',
            'security_department_description': 'Prague Lab',
            'reference_system': 'Enovia',
            'reference_key': '01075072.010',
            'manufacturing_status': None,
            'enovia_part_path_key': None,
            'restricted': False,
            'ats_number': None,
            'ats_expiration_date': None,
        }
    }
    repository.get_details.assert_called_once_with('01075072_Common_All_B680', '1')


def test_get_specification_details_normalizes_all_raw_date_fields_to_utc():
    repository = Mock()
    raw_date = datetime(2026, 9, 15, 9, 12)
    repository.get_details.return_value = _details_with_dates(
        versioneffectivedt=raw_date,
        versionapproveddt=raw_date,
        createdt=raw_date,
        moddt=raw_date,
        u_atsexpirationdate=raw_date,
    )

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    specification = result['specification']
    for field in (
        'effective_date',
        'approval_date',
        'create_date',
        'mod_date',
        'ats_expiration_date',
    ):
        assert specification[field] == '2026-09-15T13:12:00Z'


def test_get_specification_details_normalizes_winter_naive_date_to_utc():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(2026, 1, 15, 9, 12),
    )

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    assert result['specification']['create_date'] == '2026-01-15T14:12:00Z'


def test_get_specification_details_preserves_an_aware_date_in_utc():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(
            2026,
            9,
            15,
            9,
            12,
            tzinfo=ZoneInfo('Europe/Prague'),
        ),
    )

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    assert result['specification']['create_date'] == '2026-09-15T07:12:00Z'


def test_get_specification_details_preserves_null_dates():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(createdt=None)

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    assert result['specification']['create_date'] is None


def test_get_specification_details_uses_first_occurrence_for_autumn_overlap():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(2026, 11, 1, 1, 30),
    )

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    assert result['specification']['create_date'] == '2026-11-01T05:30:00Z'


def test_get_specification_details_rejects_spring_forward_gap():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(2026, 3, 8, 2, 30),
    )

    with pytest.raises(NonexistentNexusSpecificationDateError) as error:
        SpecificationDetailsService(repository).get_specification_details(
            '01075072_Common_All_B680',
            '1',
        )

    assert str(error.value) == (
        'Nexus specification date is nonexistent in the source zone.'
    )


@override_settings(TIME_ZONE='Europe/Prague')
def test_get_specification_details_serializes_utc_under_non_utc_django_timezone():
    repository = Mock()
    repository.get_details.return_value = _details_with_dates(
        createdt=datetime(2026, 9, 15, 9, 12, tzinfo=timezone.utc),
    )

    result = SpecificationDetailsService(repository).get_specification_details(
        '01075072_Common_All_B680',
        '1',
    )

    assert result['specification']['create_date'] == '2026-09-15T09:12:00Z'


def test_get_specification_details_returns_none_when_repository_has_no_record():
    repository = Mock()
    repository.get_details.return_value = None
    service = SpecificationDetailsService(repository)

    assert service.get_specification_details('missing', '1') is None


@pytest.mark.parametrize('source_status', ['P', 'C', 'A', 'E', 'X', None, 'custom'])
def test_create_specification_version_preflights_once_without_blocking_any_status(source_status):
    repository = Mock()
    repository.get_details.return_value = {
        'versionstatus': source_status,
        'createdt': 'not a valid date, irrelevant to version creation',
    }
    gateway = Mock()
    gateway.create_version.return_value = NexusSpecificationVersion('spec', '0007-revision')
    calls = Mock()
    calls.attach_mock(repository, 'repository')
    calls.attach_mock(gateway, 'gateway')

    result = SpecificationVersionService(repository, gateway).create_specification_version(
        'spec', '001', 'Approved revision',
    )

    assert result == {'specification': {'spec_id': 'spec', 'spec_version': '0007-revision'}}
    repository.get_details.assert_called_once_with('spec', '001')
    gateway.create_version.assert_called_once_with(
        spec_id='spec', spec_version='001', audit_reason='Approved revision',
    )
    assert [call[0] for call in calls.mock_calls] == [
        'repository.get_details', 'gateway.create_version',
    ]


def test_create_specification_version_missing_source_does_not_create_client_or_post():
    repository = Mock()
    repository.get_details.return_value = None

    with patch('specifications.overview.nexus_gateway.create_nexus_rest_client') as factory:
        result = SpecificationVersionService(
            repository, NexusSpecificationVersionGateway(),
        ).create_specification_version('missing-or-template', '1')

    assert result is None
    repository.get_details.assert_called_once_with('missing-or-template', '1')
    factory.assert_not_called()


def test_create_specification_version_query_failure_does_not_call_gateway():
    repository = Mock()
    repository.get_details.side_effect = NexusSpecificationsRepositoryError('private query')
    gateway = Mock()

    with pytest.raises(NexusSpecificationsRepositoryError):
        SpecificationVersionService(repository, gateway).create_specification_version('spec', '1')

    gateway.create_version.assert_not_called()


def test_create_specification_version_gateway_failure_does_not_fetch_details_again():
    repository = Mock()
    repository.get_details.return_value = {'versionstatus': 'P'}
    gateway = Mock()
    gateway.create_version.side_effect = NexusSpecificationVersionError('safe failure')

    with pytest.raises(NexusSpecificationVersionError):
        SpecificationVersionService(repository, gateway).create_specification_version('spec', '1')

    repository.get_details.assert_called_once_with('spec', '1')
    gateway.create_version.assert_called_once()
