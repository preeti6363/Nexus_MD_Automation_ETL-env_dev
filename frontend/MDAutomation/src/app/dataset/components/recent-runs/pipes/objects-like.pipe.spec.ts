import { ObjectsLikePipe } from './objects-like.pipe';
import { SampleWithBatch } from '../../../models/dataset.vm';

describe('ObjectsLikePipe', () => {
  const pipe = new ObjectsLikePipe();
  const values: SampleWithBatch[] = [
    { sample: 'Sample Alpha', batch_id: 'B-1' },
    { sample: 'Sample Beta', batch_id: 'B-2' },
    { sample: 'Sample Gamma', batch_id: 'B-1' }
  ];

  it('filters by selected batch and query', () => {
    const result = pipe.transform(values, 'alpha', 'B-1');
    expect(result).toEqual([{ sample: 'Sample Alpha', batch_id: 'B-1' }]);
  });

  it('returns all values for empty criteria', () => {
    const result = pipe.transform(values, '', null);
    expect(result).toEqual(values);
  });

  it('returns empty array for null list', () => {
    const result = pipe.transform(null, 'x', 'B-1');
    expect(result).toEqual([]);
  });
});

