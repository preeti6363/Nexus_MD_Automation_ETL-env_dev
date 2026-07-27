import { ColDef } from 'ag-grid-community';

export const ENOVIA_GRID_PAGE_SIZE = 50;
export const ENOVIA_GRID_PAGE_SIZE_OPTIONS = [5, 20, 35, 50] as const;
export const ENOVIA_GRID_TOOLTIP_SHOW_MODE = 'whenTruncated' as const;
export const ENOVIA_GRID_TOOLTIP_SHOW_DELAY = 1000;
export const ENOVIA_TWO_LINE_HEADER_CLASS = 'enovia-two-line-header';
export const ENOVIA_WRAPPED_TEXT_COLUMN_TYPE = 'enoviaWrappedText';

export type EnoviaColumnTypes = Record<typeof ENOVIA_WRAPPED_TEXT_COLUMN_TYPE, ColDef>;

export function createEnoviaDefaultColDef(): ColDef {
  return {
    headerClass: ENOVIA_TWO_LINE_HEADER_CLASS,
    tooltipValueGetter: params => {
      const value = params.valueFormatted ?? params.value;
      return value == null ? null : String(value);
    },
    wrapHeaderText: true,
  };
}

export function createEnoviaColumnTypes(): EnoviaColumnTypes {
  return {
    [ENOVIA_WRAPPED_TEXT_COLUMN_TYPE]: {
      autoHeight: true,
      cellStyle: {
        lineHeight: '1.3',
        paddingTop: '6px',
        paddingBottom: '6px',
      },
      suppressSizeToFit: true,
      wrapText: true,
    },
  };
}
