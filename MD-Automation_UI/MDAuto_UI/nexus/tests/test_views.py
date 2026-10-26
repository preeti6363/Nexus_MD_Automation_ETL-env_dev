from unittest.mock import patch

import pytest
from rest_framework.test import APIRequestFactory

from nexus import views


@pytest.mark.parametrize('department', ['SITE-A', None])
def test_product_variant_view_accepts_plan_department_without_changing_response(department):
    request = APIRequestFactory().get('/api/nexus/product_variant/PV-1')
    with patch.object(
        views, 'get_sampling_plan_from_product_variant', return_value=('SP-1', '2', department)
    ), patch.object(
        views, 'get_process_stages_and_inspection_types', return_value=(['B', 'A'], ['012'])
    ) as stages, patch.object(
        views, 'get_source_labels_and_levels', return_value=(['Analytical'], ['Full'])
    ) as sources:
        response = views.ProductVariantView.as_view()(request, product_variant_id='PV-1')

    assert response.status_code == 200
    assert response.data == {
        'process_stages': ['A', 'B'], 'inspection_types': ['012'],
        'source_labels': ['Analytical'], 'levels': ['Full'],
    }
    stages.assert_called_once_with('SP-1', '2')
    sources.assert_called_once_with('SP-1', '2')


def test_product_variant_view_preserves_missing_variant_response():
    request = APIRequestFactory().get('/api/nexus/product_variant/missing')
    with patch.object(
        views, 'get_sampling_plan_from_product_variant', return_value=(None, None, None)
    ):
        response = views.ProductVariantView.as_view()(request, product_variant_id='missing')

    assert response.status_code == 404
    assert response.data == {'product': "Product doesn't exist."}
