import mastermatchingApiMockResponse from './mock-data/enovia/mastermatchingapi.mock.json';
import {mastermatchingApiMockRoute} from './mastermatching-api.mock-route';

interface MastermatchingApiMockResponse {
  readonly master_match: readonly unknown[];
  readonly tm_match_keys: readonly unknown[];
  readonly tm_frame_mastermatching: readonly unknown[];
  readonly new_arr_mastermatching: readonly unknown[];
}

describe('mastermatchingApiMockRoute', () => {
  it('should expose POST /mdauto/mastermatchingapi/ static mock response', () => {
    expect(mastermatchingApiMockRoute.method).toBe('POST');
    expect(mastermatchingApiMockRoute.path).toBe('/mdauto/mastermatchingapi/');
    expect(mastermatchingApiMockRoute.match).toBeUndefined();
    expect(mastermatchingApiMockRoute.response as unknown).toEqual(mastermatchingApiMockResponse as unknown);
  });

  it('should provide the response shape consumed by MasterMethodMatchComponent', () => {
    const response = mastermatchingApiMockRoute.response as unknown as MastermatchingApiMockResponse;

    expect(Array.isArray(response.master_match)).toBeTrue();
    expect(Array.isArray(response.tm_match_keys)).toBeTrue();
    expect(Array.isArray(response.tm_frame_mastermatching)).toBeTrue();
    expect(Array.isArray(response.new_arr_mastermatching)).toBeTrue();
    expect(response.master_match.length).toBeGreaterThan(0);
  });
});



