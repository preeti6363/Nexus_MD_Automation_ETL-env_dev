from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

from mda_workflows.business_logic_usecase01 import UseCase01NewFppReplacesOldFpp


@pytest.fixture
def controlled_release_workflow():
    labvantage = Mock(mdma_config=SimpleNamespace(environment='test'))
    labvantage.get_products.side_effect = [
        pd.DataFrame([{'s_productversionid': '2', 'versionstatus': 'P'}]),
        pd.DataFrame([{'s_productversionid': '1', 'versionstatus': 'C'}]),
    ]
    workflow = UseCase01NewFppReplacesOldFpp(
        new_fpp_gcas='12345678',
        new_fpp_revision='001',
        old_fpp_gcas='87654321',
        old_fpp_revision='001',
        old_fpp_nexus_product_version='1',
        is_new_fpp_in_controlled_release=True,
        is_old_fpp_in_controlled_release=True,
        change_request_id='CR123',
        change_request_department='Testing',
        labvantage=labvantage,
    )
    workflow.copy_product_variant = Mock()
    workflow.update_product = Mock()
    return workflow


@pytest.mark.parametrize('columns', [[], ['s_prodvariantid', 'productionsiteaddressid']])
def test_controlled_release_without_old_variant_returns_message(controlled_release_workflow, columns):
    workflow = controlled_release_workflow
    workflow.LV.get_product_variants.return_value = pd.DataFrame(columns=columns)

    result = workflow.run_business_logic_for_controlled_release()

    assert result.success is False
    assert result.message == 'No product variant for Product 87654321.1'
    assert result.method_name == 'run_business_logic_for_controlled_release'
    workflow.LV.get_product_variants.assert_called_once_with(
        productid='87654321', productversionid='1'
    )
    workflow.copy_product_variant.assert_not_called()
    workflow.update_product.assert_not_called()


def test_controlled_release_with_old_variant_preserves_copy(controlled_release_workflow):
    workflow = controlled_release_workflow
    workflow.LV.get_product_variants.side_effect = [
        pd.DataFrame([{
            's_prodvariantid': 'VARIANT1',
            'productionsiteaddressid': 'Testing',
            'u_autoprintlabelflag': 'Y',
        }]),
        pd.DataFrame(columns=['s_prodvariantid', 'productionsiteaddressid']),
    ]

    result = workflow.run_business_logic_for_controlled_release()

    assert result.success is True
    workflow.copy_product_variant.assert_called_once_with(
        'VARIANT1', 'Testing', '12345678 Common Testing', '12345678', '2',
        u_autoprintlabelflag='Y'
    )
    workflow.update_product.assert_called_once_with(
        '12345678', '2', None, 'CR123', 'Testing'
    )