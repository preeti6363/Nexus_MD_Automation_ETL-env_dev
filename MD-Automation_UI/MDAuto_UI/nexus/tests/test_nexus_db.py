from unittest.mock import patch

import pandas as pd
import pytest

from nexus.connectors import nexus_db


@pytest.mark.parametrize('department', [None, '', '   ', float('nan'), pd.NA])
def test_get_sampling_plan_from_variant_allows_missing_department(department):
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({
            'SAMPLINGPLANID': ['SP-1'], 'SAMPLINGPLANVERSIONID': ['2'],
            'SECURITYDEPARTMENT': [department],
        }),
    ):
        assert nexus_db.get_sampling_plan_from_product_variant('PV-1') == ('SP-1', '2', None)
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()


def test_get_sampling_plan_from_variant_returns_three_nones_when_missing():
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()
    with patch.object(nexus_db.help, 'sql_query_utility', return_value=pd.DataFrame()):
        assert nexus_db.get_sampling_plan_from_product_variant('missing') == (None, None, None)
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()


def test_get_sysuserid_from_logonname_returns_first_match():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({'SYSUSERID': ['ID123']}),
    ) as sql_query_utility:
        result = nexus_db.get_sysuserid_from_logonname('TestUser')

    assert result == 'ID123'
    sql_query_utility.assert_called_once_with(
        "SELECT s.SYSUSERID FROM SYSUSER s WHERE s.LOGONNAME = :logon_name",
        params={'logon_name': 'TestUser'},
    )


def test_get_sysuserid_from_logonname_returns_empty_when_not_found():
    with patch.object(nexus_db.help, 'sql_query_utility', return_value=pd.DataFrame()):
        result = nexus_db.get_sysuserid_from_logonname('unknown.user')

    assert result == ''


def test_get_product_variants_binds_numeric_product_id_as_text():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({'S_PRODVARIANTID': ['VARIANT1']}),
    ) as sql_query_utility:
        result = nexus_db.get_product_variants_from_product(10062521)

    assert result == ['VARIANT1']
    assert sql_query_utility.call_args.kwargs['params'] == {'product_id': '10062521'}


def test_get_sampling_plan_from_variant_binds_numeric_ids_as_text():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        side_effect=[
            pd.DataFrame({'SAMPLINGPLANID': [123], 'SAMPLINGPLANVERSIONID': [''], 'SECURITYDEPARTMENT': [None]}),
            pd.DataFrame({'S_SAMPLINGPLANVERSIONID': [2], 'SECURITYDEPARTMENT': ['SITE-A']}),
        ],
    ) as sql_query_utility:
        nexus_db.get_sampling_plan_from_product_variant(456)

    assert sql_query_utility.call_args_list[0].kwargs['params'] == {
        'product_variant_id': '456',
    }
    assert sql_query_utility.call_args_list[1].kwargs['params'] == {
        'sampling_plan_id': '123',
    }


@pytest.mark.parametrize('missing_version', [None, '', float('nan'), pd.NA])
@pytest.mark.parametrize('current_version', [None, '', '3'])
@pytest.mark.parametrize('fallback_version', ['1', 1])
def test_get_sampling_plan_from_variant_resolves_missing_version(missing_version, current_version, fallback_version):
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()
    current_versions = (
        pd.DataFrame() if current_version is None
        else pd.DataFrame({'S_SAMPLINGPLANVERSIONID': [current_version], 'SECURITYDEPARTMENT': ['CURRENT-SITE']})
    )
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        side_effect=[
            pd.DataFrame({'SAMPLINGPLANID': ['PLAN1'], 'SAMPLINGPLANVERSIONID': [missing_version], 'SECURITYDEPARTMENT': [None]}),
            current_versions,
            pd.DataFrame({'S_SAMPLINGPLANVERSIONID': [fallback_version], 'SECURITYDEPARTMENT': ['FALLBACK-SITE']}),
        ],
    ) as sql_query_utility:
        result = nexus_db.get_sampling_plan_from_product_variant('missing-version-variant')

    assert result == (
        'PLAN1', current_version or fallback_version,
        'CURRENT-SITE' if current_version else 'FALLBACK-SITE',
    )
    if current_version:
        assert sql_query_utility.call_count == 2
    else:
        assert sql_query_utility.call_count == 3
        assert sql_query_utility.call_args.kwargs['params'] == {
            'sampling_plan_id': 'PLAN1',
            'sampling_plan_version_id': '1',
        }
        assert 'S_SAMPLINGPLANVERSIONID = :sampling_plan_version_id' in sql_query_utility.call_args.args[0]
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()


def test_get_sampling_plan_from_variant_does_not_invent_missing_version():
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        side_effect=[
            pd.DataFrame({'SAMPLINGPLANID': ['PLAN1'], 'SAMPLINGPLANVERSIONID': [None], 'SECURITYDEPARTMENT': [None]}),
            pd.DataFrame(),
            pd.DataFrame(),
        ],
    ):
        result = nexus_db.get_sampling_plan_from_product_variant('unresolved-version-variant')

    assert result == ('PLAN1', None, None)
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()


def test_get_sampling_plan_from_variant_preserves_explicit_version():
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({'SAMPLINGPLANID': ['PLAN1'], 'SAMPLINGPLANVERSIONID': ['2'], 'SECURITYDEPARTMENT': ['SITE-A']}),
    ) as sql_query_utility:
        result = nexus_db.get_sampling_plan_from_product_variant('explicit-version-variant')

    assert result == ('PLAN1', '2', 'SITE-A')
    sql_query_utility.assert_called_once()
    query = sql_query_utility.call_args.args[0]
    assert 'sp.S_SAMPLINGPLANID = pv.SAMPLINGPLANID' in query
    assert 'sp.S_SAMPLINGPLANVERSIONID = pv.SAMPLINGPLANVERSIONID' in query
    nexus_db.get_sampling_plan_from_product_variant.cache_clear()


def test_get_sampling_plan_linked_specs_binds_numeric_ids_as_text():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({'SPECID': ['SPEC1'], 'SPECVERSIONID': ['1']}),
    ) as sql_query_utility:
        result = nexus_db.get_sampling_plan_linked_specs(123, 1)

    assert result == {'SPEC1': {'1'}}
    assert sql_query_utility.call_args.kwargs['params'] == {
        'sampling_plan_id': '123',
        'sampling_plan_version_id': '1',
    }


def test_get_pinned_spec_records_queries_exact_versions_without_status_filter():
    with patch.object(
        nexus_db.help, 'sql_query_utility',
        return_value=pd.DataFrame({
            'SPECID': ['SPEC1'],
            'SPECVERSIONID': ['2'],
            'SPEC_VERSIONSTATUS': ['R'],
        }),
    ) as sql_query_utility:
        result = nexus_db.get_pinned_spec_records({
            'SPEC1': {'2', 'C'},
            'SPEC2': {'C'},
        })

    assert result == {('SPEC1', '2'): {'spec_version_id': '2', 'spec_status': 'R'}}
    query, kwargs = sql_query_utility.call_args
    assert 'VERSIONSTATUS IN' not in query
    assert kwargs['params'] == {
        'spec_id_0': 'SPEC1',
        'spec_version_id_0': '2',
    }


def test_get_pinned_spec_records_skips_dynamic_or_non_numeric_links():
    with patch.object(nexus_db.help, 'sql_query_utility') as sql_query_utility:
        result = nexus_db.get_pinned_spec_records({'SPEC1': {'C', 'latest'}})

    assert result == {}
    sql_query_utility.assert_not_called()
