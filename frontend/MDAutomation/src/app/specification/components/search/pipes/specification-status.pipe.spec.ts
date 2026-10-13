import { SpecificationStatusPipe } from './specification-status.pipe';

describe('SpecificationStatusPipe', () => {
  const pipe = new SpecificationStatusPipe();

  it('maps Active to a dark-green pill', () => {
    expect(pipe.transform('A')).toEqual({
      label: 'Active',
      severity: 'success',
      styleClass: 'specification-status--active',
      isPill: true
    });
  });

  it('maps Current to the default PrimeNG success pill', () => {
    expect(pipe.transform('C')).toEqual({
      label: 'Current',
      severity: 'success',
      isPill: true
    });
  });

  it('maps Expired and Provisional to their designated PrimeNG severities', () => {
    expect(pipe.transform('E')).toEqual({ label: 'Expired', severity: 'secondary', isPill: true });
    expect(pipe.transform('P')).toEqual({ label: 'Provisional', severity: 'info', isPill: true });
  });

  it('renders absent statuses as an em dash without a pill', () => {
    expect(pipe.transform(null)).toEqual({ label: '—', isPill: false });
    expect(pipe.transform(undefined)).toEqual({ label: '—', isPill: false });
  });

  it('preserves non-canonical and unknown statuses without a pill', () => {
    expect(pipe.transform(' c ')).toEqual({ label: ' c ', isPill: false });
    expect(pipe.transform('unknown')).toEqual({ label: 'unknown', isPill: false });
  });
});
