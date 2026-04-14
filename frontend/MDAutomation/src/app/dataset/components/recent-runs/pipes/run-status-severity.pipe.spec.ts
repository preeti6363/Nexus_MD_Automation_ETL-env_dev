import { RunStatusSeverityPipe } from './run-status-severity.pipe';

describe('RunStatusSeverityPipe', () => {
  const pipe = new RunStatusSeverityPipe();

  it('maps known statuses to expected severities', () => {
    expect(pipe.transform('success')).toBe('success');
    expect(pipe.transform('error')).toBe('danger');
    expect(pipe.transform('pending')).toBe('primary');
  });

  it('returns secondary for unknown and empty statuses', () => {
    expect(pipe.transform('unknown')).toBe('secondary');
    expect(pipe.transform('   ')).toBe('secondary');
    expect(pipe.transform(null)).toBe('secondary');
    expect(pipe.transform(undefined)).toBe('secondary');
  });
});

