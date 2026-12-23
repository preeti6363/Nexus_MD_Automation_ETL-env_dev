from unittest.mock import patch

import pandas as pd

from mda_workflows.services.labvantage import Services


def make_service():
    service = Services.__new__(Services)
    service.addsdi_url = 'https://example/labvantage/rest/actions/AddSDI'
    service.headers = {'authorization': 'Token test'}
    service.verify = False
    return service


@patch('mda_workflows.services.labvantage.make_api_request')
def test_create_payload_copies_auto_print_label_yes(make_request):
    service = make_service()
    frame = pd.DataFrame([{
        'currentstateid': 'Unqualified',
        'productionsiteaddressid': 'C104',
        'productionsiteaddresstype': 'Organization',
        'prodvariantdesc': '12345678 Common C104',
        'prodvarianttype': 'Finished',
        'prodvariantruleid': 'ManuallyAdjusted',
        'samplingplanid': '12345678_Common_C104',
        'productid': '12345678',
        'productversionid': '1',
        'u_autoreleaseflag': 'N',
        'u_distributionregion': '',
        'u_typeofwork': 'GxP',
        'u_autoprintlabelflag': 'Y',
    }])

    service.create_product_variant(frame)

    assert make_request.call_args.kwargs['json']['u_autoprintlabelflag'] == 'Y'


@patch('mda_workflows.services.labvantage.make_api_request')
def test_copy_payload_copies_auto_print_label_no(make_request):
    service = make_service()

    service.copy_product_variant(
        'VARIANT1',
        new_prodvariantdesc='12345678 Common C104',
        new_productid='12345678',
        new_productversionid='1',
        u_autoprintlabelflag='N',
    )

    assert make_request.call_args.kwargs['json']['u_autoprintlabelflag'] == 'N'
