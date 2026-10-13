import { specificationSelectionKey } from './specification-selection.model';

describe('specificationSelectionKey', () => {
  it('serializes the exact ID and version as an ordered JSON tuple', () => {
    expect(specificationSelectionKey({
      specificationId: 'SPEC-123',
      specificationVersion: '2.0'
    })).toBe('["SPEC-123","2.0"]');
  });

  it('distinguishes versions of the same specification and reversed pairs', () => {
    const key = specificationSelectionKey({ specificationId: 'A', specificationVersion: 'B' });

    expect(key).not.toBe(specificationSelectionKey({ specificationId: 'A', specificationVersion: 'C' }));
    expect(key).not.toBe(specificationSelectionKey({ specificationId: 'B', specificationVersion: 'A' }));
  });

  it('avoids delimiter, quotation, escape, and tuple-boundary collisions', () => {
    const pairs = [
      { specificationId: 'A|B', specificationVersion: 'C' },
      { specificationId: 'A', specificationVersion: 'B|C' },
      { specificationId: 'A:B', specificationVersion: 'C' },
      { specificationId: 'A', specificationVersion: 'B:C' },
      { specificationId: 'A","B', specificationVersion: 'C' },
      { specificationId: 'A', specificationVersion: 'B","C' },
      { specificationId: 'A\\B', specificationVersion: 'C' },
      { specificationId: 'A', specificationVersion: '\\B,C' }
    ];

    expect(new Set(pairs.map(specificationSelectionKey)).size).toBe(pairs.length);
    pairs.forEach((pair) => {
      const tuple: unknown = JSON.parse(specificationSelectionKey(pair));
      expect(tuple).toEqual([pair.specificationId, pair.specificationVersion]);
    });
  });

  it('does not trim or alias identity values', () => {
    expect(specificationSelectionKey({ specificationId: ' A', specificationVersion: 'B' }))
      .not.toBe(specificationSelectionKey({ specificationId: 'A', specificationVersion: 'B' }));
  });
});
