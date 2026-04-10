import { getAllBatches, getAllSamplesWithBatch, getTotalSamplesCount } from './recent-runs-table.utils';

describe('recent-runs-table.utils', () => {
  const objectsCreated = [
    { batch_id: 'B-1', samples: ['S1', 'S2'] },
    { batch_id: 'B-2', samples: ['S3'] }
  ];

  it('returns all batches', () => {
    expect(getAllBatches(objectsCreated)).toEqual(['B-1', 'B-2']);
  });

  it('flattens samples with batch id', () => {
    expect(getAllSamplesWithBatch(objectsCreated)).toEqual([
      { sample: 'S1', batch_id: 'B-1' },
      { sample: 'S2', batch_id: 'B-1' },
      { sample: 'S3', batch_id: 'B-2' }
    ]);
  });

  it('counts samples', () => {
    expect(getTotalSamplesCount(objectsCreated)).toBe(3);
    expect(getTotalSamplesCount([])).toBe(0);
    expect(getTotalSamplesCount(null)).toBe(0);
  });
});

