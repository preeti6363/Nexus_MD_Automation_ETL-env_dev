import { Pipe, PipeTransform } from '@angular/core';

const EMPTY_DATE = '—';
const TIMEZONE_AWARE_ISO_DATE_TIME = /^(\d{4})-(\d{2})-(\d{2})T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;

@Pipe({
  name: 'specificationDetailDate',
  standalone: true
})
export class SpecificationDetailDatePipe implements PipeTransform {
  transform(value: string | null | undefined): string {
    return formatSpecificationDetailDate(value, resolveUserTimeZone());
  }
}

export function formatSpecificationDetailDate(
  value: string | null | undefined,
  timeZone: string | null
): string {
  const match = value ? TIMEZONE_AWARE_ISO_DATE_TIME.exec(value) : null;
  if (!value || !timeZone || match === null || !isValidCalendarDate(match)) {
    return EMPTY_DATE;
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return EMPTY_DATE;
  }

  try {
    const parts = new Intl.DateTimeFormat('en-GB', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
      timeZone,
      timeZoneName: 'short'
    }).formatToParts(date);
    const day = getPart(parts, 'day');
    const month = getPart(parts, 'month');
    const year = getPart(parts, 'year');
    const hour = getPart(parts, 'hour');
    const minute = getPart(parts, 'minute');
    const timeZoneName = getPart(parts, 'timeZoneName');

    return day && month && year && hour && minute && timeZoneName
      ? `${day} ${month} ${year} ${hour}:${minute} ${timeZoneName}`
      : EMPTY_DATE;
  } catch (error: unknown) {
    if (error instanceof RangeError) {
      return EMPTY_DATE;
    }

    throw error;
  }
}

function resolveUserTimeZone(): string | null {
  if (typeof Intl === 'undefined' || typeof Intl.DateTimeFormat !== 'function') {
    return null;
  }

  return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
}

function getPart(parts: Intl.DateTimeFormatPart[], type: string): string | null {
  const part = parts.find((datePart) => datePart.type === type);

  return part ? part.value : null;
}

function isValidCalendarDate(match: RegExpExecArray): boolean {
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);

  if (month < 1 || month > 12 || day < 1) {
    return false;
  }

  const daysInMonth = month === 2
    ? (year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0) ? 29 : 28)
    : [4, 6, 9, 11].includes(month) ? 30 : 31;

  return day <= daysInMonth;
}
