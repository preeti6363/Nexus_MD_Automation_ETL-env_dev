import masterframeApiMockResponse from './mock-data/enovia/masterframeapi.mock.json';

import {MockApiRoute} from '../mock-api.models';

export const masterframeApiMockRoute: MockApiRoute = {
  method: 'POST',
  path: '/mdauto/masterframeapi/',
  response: masterframeApiMockResponse,
};
