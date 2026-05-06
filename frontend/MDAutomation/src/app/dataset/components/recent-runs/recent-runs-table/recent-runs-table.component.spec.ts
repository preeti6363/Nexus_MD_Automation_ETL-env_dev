import { RecentRunsTableComponent } from './recent-runs-table.component';
import { RecentRunRowVm } from '../../../models/dataset.vm';

describe('RecentRunsTableComponent', () => {
  const run: RecentRunRowVm = {
    id: 1,
    title: 'Run 1',
    createdAt: '2026-04-09T10:00:00Z',
    status: 'success',
    details: 'ok',
    objectsCreated: [],
    batches: ['B-1', 'B-2'],
    samplesWithBatch: [
      { sample: 'S1', batch_id: 'B-1' },
      { sample: 'S2', batch_id: 'B-2' }
    ],
    totalBatches: 2,
    totalSamples: 2
  };

  it('returns skeleton rows when loading', () => {
    const component = new RecentRunsTableComponent();
    component.loading = true;
    component.rows = 3;

    expect(component.tableValue.length).toBe(3);
  });

  it('toggles batch selection for run', () => {
    const component = new RecentRunsTableComponent();

    component.onBatchChipClick(run, 'B-1');
    expect(component.isBatchSelected(run, 'B-1')).toBe(true);

    component.onBatchChipClick(run, 'B-1');
    expect(component.isBatchSelected(run, 'B-1')).toBe(false);
  });

  it('stores and trims object filter for run', () => {
    const component = new RecentRunsTableComponent();

    component.setObjectsFilter(run, '  abc  ');

    expect(component.getObjectsFilter(run)).toBe('abc');
  });

  it('emits download request instead of direct side effects', () => {
    const component = new RecentRunsTableComponent();
    const emitSpy = spyOn(component.downloadRequested, 'emit');

    component.downloadRun(run);

    expect(emitSpy).toHaveBeenCalledWith(1);
  });

  it('does not emit download request when status is error', () => {
    const component = new RecentRunsTableComponent();
    const emitSpy = spyOn(component.downloadRequested, 'emit');
    const errorRun: RecentRunRowVm = { ...run, status: 'ERROR' };

    component.downloadRun(errorRun);

    expect(emitSpy).not.toHaveBeenCalled();
    expect(component.isDownloadDisabled(errorRun)).toBe(true);
  });
});

