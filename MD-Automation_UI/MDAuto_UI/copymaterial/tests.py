from django.test import TestCase
from unittest.mock import patch

from copymaterial.views import parse_auto_print_label
from copymaterial.models import CopyMaterialItem
from mda_workflows.services.labvantage import Services


class CopyMaterialAutoPrintLabelTests(TestCase):
    def test_new_item_defaults_auto_print_label_to_false(self):
        item = CopyMaterialItem(
            title='Test',
            product_id='01075364',
            enovia_product_revision='013',
            source_site='B680',
            target_site='0386',
            change_request='CR123',
        )

        self.assertIs(item.auto_print_label, False)

    def test_yes_values_enable_auto_print_label(self):
        self.assertTrue(parse_auto_print_label('Yes'))
        self.assertTrue(parse_auto_print_label('Y'))
        self.assertTrue(parse_auto_print_label(True))

    def test_no_or_missing_values_disable_auto_print_label(self):
        self.assertFalse(parse_auto_print_label('No'))
        self.assertFalse(parse_auto_print_label('N'))
        self.assertFalse(parse_auto_print_label(None))

    @patch('mda_workflows.services.labvantage.make_api_request')
    def test_labvantage_payload_contains_selected_auto_print_label(self, make_request):
        service = Services.__new__(Services)
        service.addsdi_url = 'https://example/labvantage/rest/actions/AddSDI'
        service.headers = {'authorization': 'Token test'}
        service.verify = False

        service.create_product_variant_v2(
            currentstateid='Unqualified',
            productionsiteaddressid='C104',
            productionsiteaddresstype='Organization',
            prodvariantdesc='Test Variant',
            prodvarianttype='Finished',
            prodvariantruleid='ManuallyAdjusted',
            samplingplanid='Test_SamplingPlan',
            supplieraddressid='',
            productid='10062521',
            productversionid='1',
            u_autoreleaseflag='N',
            u_typeofwork='GxP',
            u_autoprintlabelflag='Y',
        )

        payload = make_request.call_args.kwargs['json']
        self.assertEqual(payload['u_autoprintlabelflag'], 'Y')
