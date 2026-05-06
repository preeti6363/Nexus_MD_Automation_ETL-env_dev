import { DatasetOptionsFacade } from './dataset-options.facade';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let captured: T;
  const subscription = stream$.subscribe((value: T) => {
    captured = value;
  });
  subscription.unsubscribe();
  return captured as T;
}

describe('DatasetOptionsFacade', () => {
  let facade: DatasetOptionsFacade;

  beforeEach(() => {
    facade = new DatasetOptionsFacade();
  });

  it('reset() clears options and resets flags', () => {
    facade.setValidProductProvided(true);
    facade.setProductVariantSelected(true);
    facade.setLoadingPV(true);
    facade.setLoading(true);

    facade.setProductVariants([{ label: 'A', value: 'A' }]);
    facade.setInspectionTypes([{ label: 'B', value: 'B' }]);
    facade.setLevels([{ label: 'L1', value: 'L1' }]);
    facade.setProcessStages([{ label: 'Stage 1', value: 'Stage 1' }]);
    facade.setSourceLabels([{ label: 'SRC', value: 'SRC' }]);

    facade.reset();

    expect(latestValue(facade.validProductProvided$)).toBe(false);
    expect(latestValue(facade.productVariantSelected$)).toBe(false);
    expect(latestValue(facade.loadingPV$)).toBe(false);
    expect(latestValue(facade.loading$)).toBe(false);

    expect(latestValue(facade.productVariants$)).toEqual([]);
    expect(latestValue(facade.inspectionTypes$)).toEqual([]);
    expect(latestValue(facade.levels$)).toEqual([]);
    expect(latestValue(facade.processStages$)).toEqual([]);
    expect(latestValue(facade.sourceLabels$)).toEqual([]);
  });
});

