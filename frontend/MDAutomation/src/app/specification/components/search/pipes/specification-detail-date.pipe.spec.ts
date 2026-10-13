import {
  formatSpecificationDetailDate,
  SpecificationDetailDatePipe
} from './specification-detail-date.pipe';

describe('SpecificationDetailDatePipe', () => {
  it('converts UTC to Prague time without seconds and displays a timezone abbreviation', () => {
    expect(formatSpecificationDetailDate('2024-06-21T11:36:45Z', 'Europe/Prague'))
      .toMatch(/^21 Jun 2024 13:36 (CEST|GMT\+0?2(?::00)?)$/);
  });

  it('formats the same instant in another user timezone', () => {
    expect(formatSpecificationDetailDate('2024-06-21T11:36:45Z', 'America/New_York'))
      .toMatch(/^21 Jun 2024 07:36 (EDT|GMT-0?4(?::00)?)$/);
  });

  it('returns an em dash for absent, malformed, unzoned, or unsupported dates', () => {
    expect(formatSpecificationDetailDate(null, 'Europe/Prague')).toBe('—');
    expect(formatSpecificationDetailDate('not-a-date', 'Europe/Prague')).toBe('—');
    expect(formatSpecificationDetailDate('2024-06-21T11:36:45', 'Europe/Prague')).toBe('—');
    expect(formatSpecificationDetailDate('2026-02-29T11:36:45Z', 'Europe/Prague')).toBe('—');
    expect(formatSpecificationDetailDate('2024-06-21T11:36:45Z', null)).toBe('—');
    expect(formatSpecificationDetailDate('2024-06-21T11:36:45Z', 'Invalid/Timezone')).toBe('—');
  });

  it('applies the user timezone offset at a daylight-saving transition', () => {
    expect(formatSpecificationDetailDate('2024-03-31T01:30:00Z', 'Europe/Prague'))
      .toMatch(/^31 Mar 2024 03:30 (CEST|GMT\+0?2(?::00)?)$/);
  });

  it('uses the winter timezone abbreviation outside daylight saving time', () => {
    expect(formatSpecificationDetailDate('2024-01-21T11:36:45Z', 'Europe/Prague'))
      .toMatch(/^21 Jan 2024 12:36 (CET|GMT\+0?1(?::00)?)$/);
  });

  it('uses the browser timezone and displays it when called as a pipe', () => {
    const formattedDate = new SpecificationDetailDatePipe().transform('2024-06-21T11:36:45Z');

    expect(formattedDate).toMatch(/^21 Jun 2024 \d{2}:36 (?:[A-Z]{2,5}|GMT[+-]\d{1,2}(?::\d{2})?)$/);
  });
});
