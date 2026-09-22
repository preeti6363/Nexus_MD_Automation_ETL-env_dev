from datetime import datetime, timezone
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest
from django.test import override_settings

from specifications.overview.nexus_repository import NexusSpecificationsPage
from specifications.overview.services import (
    NonexistentNexusSpecificationDateError,
    SpecificationDetailsService,
    SpecificationEditOptionsService,
    SpecificationSearchService,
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


def test_get_edit_options_combines_canonical_static_options_and_spec_usage():
    repository = Mock()
    repository.get_spec_usage_options.return_value = [
        {'value': 'Product', 'label': 'SAP Materials'},
        {'value': 'Sample', 'label': None},
    ]
    repository.get_reference_system_options.return_value = [
        {'value': 'Enovia', 'label': 'Enovia'},
        {'value': 'New Chapter', 'label': 'New Chapter'},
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
            {'value': 'Sample', 'label': None},
        ],
        'reference_system': [
            {'value': 'Enovia', 'label': 'Enovia'},
            {'value': 'New Chapter', 'label': 'New Chapter'},
        ],
    }
    repository.get_spec_usage_options.assert_called_once_with()
    repository.get_reference_system_options.assert_called_once_with()


def test_get_edit_options_keeps_static_options_when_spec_usage_is_empty():
    repository = Mock()
    repository.get_spec_usage_options.return_value = []
    repository.get_reference_system_options.return_value = []

    result = SpecificationEditOptionsService(repository).get_edit_options()

    assert result['spec_usage'] == []
    assert result['reference_system'] == []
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
