import {productApiMockRoute} from './mock-api/product-api.mock-route';
import {masterframeApiMockRoute} from './mock-api/masterframe-api.mock-route';
import {mastermatchingApiMockRoute} from './mock-api/mastermatching-api.mock-route';
import {tableColumnSettingsMockRoutes} from './mock-api/table-column-settings.mock-route';
import {MockApiRoute} from './mock-api.models';

export const mockApiRoutes: readonly MockApiRoute[] = [
  productApiMockRoute,
  masterframeApiMockRoute,
  mastermatchingApiMockRoute,
  ...tableColumnSettingsMockRoutes,
];
