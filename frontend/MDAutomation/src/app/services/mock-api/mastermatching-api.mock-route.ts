import mastermatchingApiMockResponse from './mock-data/enovia/mastermatchingapi.mock.json';

import {MockApiRoute} from '../mock-api.models';

export const mastermatchingApiMockRoute: MockApiRoute = {
  method: 'POST',
  path: '/mdauto/mastermatchingapi/',
  response: mastermatchingApiMockResponse,
};
