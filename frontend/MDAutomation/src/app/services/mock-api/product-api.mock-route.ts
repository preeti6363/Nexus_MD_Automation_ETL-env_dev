import productApiMockResponse from './mock-data/enovia/productapi.mock.json';

import {MockApiRoute} from '../mock-api.models';

export const productApiMockRoute: MockApiRoute = {
  method: 'POST',
  path: '/mdauto/productapi/',
  response: productApiMockResponse,
};
