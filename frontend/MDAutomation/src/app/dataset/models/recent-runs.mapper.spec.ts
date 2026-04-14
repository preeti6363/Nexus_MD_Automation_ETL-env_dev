import { BatchHistoryResponse } from './dataset.dto';
import { mapBatchHistoryItemToVm, mapBatchHistoryResponseToVm } from './recent-runs.mapper';

describe('recent-runs.mapper', () => {
  const response: BatchHistoryResponse = {
    count: 2,
    next: null,
    previous: null,
    results: [
      {
        id: 1,
        title: 'Run 1',
        created_at: '2026-04-09T10:00:00Z',
        batch: 'Batch-A',
        status: 'success',
        details: 'done',
        objects_created: [
          { batch_id: 'B-1', samples: ['S1', 'S2'] },
          { batch_id: 'B-2', samples: ['S3'] }
        ]
      }
    ]
  };

  it('maps single batch history item to row vm', () => {
    const vm = mapBatchHistoryItemToVm(response.results[0]);

    expect(vm.createdAt).toBe('2026-04-09T10:00:00Z');
    expect(vm.totalBatches).toBe(2);
    expect(vm.totalSamples).toBe(3);
    expect(vm.samplesWithBatch[0]).toEqual({ sample: 'S1', batch_id: 'B-1' });
  });

  it('maps response to page vm', () => {
    const vm = mapBatchHistoryResponseToVm(response);

    expect(vm.totalRecords).toBe(2);
    expect(vm.rows.length).toBe(1);
  });
});

