import {HttpRequest} from '@angular/common/http';

import enoviaMasterFrameColumnSettingsMockResponse from './mock-data/enovia/master-frame-column-settings.mock.json';
import enoviaMasterMethodMatchColumnSettingsMockResponse from './mock-data/enovia/master-method-match-column-settings.mock.json';
import enoviaMasterSmeReviewColumnSettingsMockResponse from './mock-data/enovia/master-sme-review-column-settings.mock.json';
import enoviaMethodMatchColumnSettingsMockResponse from './mock-data/enovia/method-match-column-settings.mock.json';
import enoviaProductColumnSettingsMockResponse from './mock-data/enovia/product-column-settings.mock.json';
import enoviaSmeReviewColumnSettingsMockResponse from './mock-data/enovia/sme-review-column-settings.mock.json';
import enoviaTestMethodColumnSettingsMockResponse from './mock-data/enovia/test-method-column-settings.mock.json';

import {MockApiJsonObject, MockApiResponse, MockApiRoute} from '../mock-api.models';

interface MockColumnSettingsDto extends MockApiJsonObject {
  readonly column_name: string;
  readonly column_label: string;
  readonly hidden: boolean;
  readonly order_num: number;
}

interface MockTableColumnSettingsDto extends MockApiJsonObject {
  readonly table_id: string;
  readonly columns: readonly MockColumnSettingsDto[];
  readonly version?: number;
  readonly updated_at?: string;
}

interface MockTableColumnSettingsListDto extends MockApiJsonObject {
  readonly settings: readonly MockTableColumnSettingsDto[];
}

const TABLE_COLUMN_SETTINGS_USER_HEADER = 'X-MDAuto-User';

const tableColumnSettingsSeedByTableId: Readonly<Record<string, MockTableColumnSettingsDto>> = {
  'enovia.master-frame': enoviaMasterFrameColumnSettingsMockResponse,
  'enovia.master-method-match': enoviaMasterMethodMatchColumnSettingsMockResponse,
  'enovia.master-sme-review': enoviaMasterSmeReviewColumnSettingsMockResponse,
  'enovia.method-match': enoviaMethodMatchColumnSettingsMockResponse,
  'enovia.prod': enoviaProductColumnSettingsMockResponse,
  'enovia.sme-review': enoviaSmeReviewColumnSettingsMockResponse,
  'enovia.test-method': enoviaTestMethodColumnSettingsMockResponse,
};

interface SaveTableColumnSettingsValidationSuccess {
  readonly valid: true;
  readonly config: MockTableColumnSettingsDto;
}

interface SaveColumnSettingsValidationSuccess {
  readonly valid: true;
  readonly config: MockColumnSettingsDto;
}

interface SaveTableColumnSettingsValidationError {
  readonly valid: false;
  readonly response: MockApiResponse;
}

type SaveTableColumnSettingsValidationResult = SaveTableColumnSettingsValidationSuccess | SaveTableColumnSettingsValidationError;
type SaveColumnSettingsValidationResult = SaveColumnSettingsValidationSuccess | SaveTableColumnSettingsValidationError;

export function createTableColumnSettingsMockRoutes(
  seedByTableId: Readonly<Record<string, MockTableColumnSettingsDto>> = tableColumnSettingsSeedByTableId
): readonly MockApiRoute[] {
  const tableColumnSettingsStoreByTableId = cloneTableColumnSettingsStore(seedByTableId);

  return [
    {
      method: 'GET',
      path: '/mdauto/table-column-settings/',
      match: request => supportsTableColumnSettingsRequest(request, tableColumnSettingsStoreByTableId),
      response: request => getTableColumnSettings(request, tableColumnSettingsStoreByTableId),
    },
    {
      method: 'PUT',
      path: '/mdauto/table-column-settings/',
      match: request => supportsTableColumnSettingsRequest(request, tableColumnSettingsStoreByTableId),
      response: request => saveTableColumnSettings(request, tableColumnSettingsStoreByTableId),
    },
    {
      method: 'GET',
      path: '/mdauto/table-column-settings/all/',
      response: request => getAllTableColumnSettings(request, tableColumnSettingsStoreByTableId),
    },
  ];
}

export const tableColumnSettingsMockRoutes: readonly MockApiRoute[] = createTableColumnSettingsMockRoutes();

function supportsTableColumnSettingsRequest(
  request: HttpRequest<unknown>,
  storeByTableId: Readonly<Record<string, MockTableColumnSettingsDto>>
): boolean {
  return Boolean(storeByTableId[getTableId(request)]);
}

function getTableColumnSettings(
  request: HttpRequest<unknown>,
  storeByTableId: Readonly<Record<string, MockTableColumnSettingsDto>>
): MockTableColumnSettingsDto {
  return cloneTableColumnSettings(storeByTableId[getTableId(request)]);
}

function saveTableColumnSettings(
  request: HttpRequest<unknown>,
  storeByTableId: Record<string, MockTableColumnSettingsDto>
): MockTableColumnSettingsDto | MockApiResponse {
  const tableId = getTableId(request);
  const currentConfig = storeByTableId[tableId];
  const validationResult = toTableColumnSettingsDto(request.body, tableId);

  if (validationResult.valid === false) {
    return validationResult.response;
  }

  const nextConfig: MockTableColumnSettingsDto = {
    ...validationResult.config,
    table_id: tableId,
    version: (currentConfig.version || 0) + 1,
    updated_at: new Date().toISOString(),
  };

  storeByTableId[tableId] = cloneTableColumnSettings(nextConfig);

  return cloneTableColumnSettings(nextConfig);
}

function getAllTableColumnSettings(
  request: HttpRequest<unknown>,
  storeByTableId: Readonly<Record<string, MockTableColumnSettingsDto>>
): MockTableColumnSettingsListDto | MockApiResponse {
  const userKey = (request.headers.get(TABLE_COLUMN_SETTINGS_USER_HEADER) || '').trim();

  if (!userKey) {
    return validationError('Header X-MDAuto-User is required.').response;
  }

  const settings = Object.keys(storeByTableId)
    .sort()
    .map(tableId => cloneTableColumnSettings(storeByTableId[tableId]));

  return {settings};
}

function getTableId(request: HttpRequest<unknown>): string {
  const tableIdFromParams = request.params.get('tableid');

  if (tableIdFromParams) {
    return tableIdFromParams.trim();
  }

  const parsedUrl = new URL(request.urlWithParams, 'http://mock.local');
  return (parsedUrl.searchParams.get('tableid') || '').trim();
}

function toTableColumnSettingsDto(body: unknown, tableId: string): SaveTableColumnSettingsValidationResult {
  if (!isRecord(body)) {
    return validationError('Request body must be an object.');
  }

  const bodyTableId = 'table_id' in body ? toText(body.table_id) : '';

  if (!bodyTableId) {
    return validationError('Request body table_id is required.');
  }

  if (bodyTableId !== tableId) {
    return validationError('Request body table_id must match query parameter tableid.');
  }

  if (!Array.isArray(body.columns)) {
    return validationError('Request body columns must be an array.');
  }

  if (body.columns.length === 0) {
    return {
      valid: true,
      config: {
        table_id: tableId,
        columns: [],
      },
    };
  }

  const columnNames = new Set<string>();
  const columns: MockColumnSettingsDto[] = [];

  for (let index = 0; index < body.columns.length; index += 1) {
    const columnResult = toColumnSettingsDto(body.columns[index], index);

    if (columnResult.valid === false) {
      return {
        valid: false,
        response: columnResult.response,
      };
    }

    if (columnNames.has(columnResult.config.column_name)) {
      return validationError(`Duplicate column_name is not allowed: ${columnResult.config.column_name}.`);
    }

    columnNames.add(columnResult.config.column_name);
    columns.push(columnResult.config);
  }

  return {
    valid: true,
    config: {
      table_id: tableId,
      columns,
    },
  };
}

function toColumnSettingsDto(column: unknown, index: number): SaveColumnSettingsValidationResult {
  if (!isRecord(column)) {
    return validationError(`Column at index ${index} must be an object.`);
  }

  const columnName = toText(column.column_name);

  if (!columnName) {
    return validationError(`Column at index ${index} must have a non-empty column_name.`);
  }

  if (typeof column.hidden !== 'boolean') {
    return validationError(`Column ${columnName} must have boolean hidden value.`);
  }

  if (!isValidOrderNum(column.order_num)) {
    return validationError(`Column ${columnName} must have order_num as a finite number greater than or equal to 0.`);
  }

  return {
    valid: true,
    config: {
      column_name: columnName,
      column_label: toText(column.column_label) || columnName,
      hidden: column.hidden,
      order_num: column.order_num,
    },
  };
}

function toText(value: unknown): string {
  return typeof value === 'string' ? value.trim() : '';
}

function isValidOrderNum(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function cloneTableColumnSettingsStore(
  source: Readonly<Record<string, MockTableColumnSettingsDto>>
): Record<string, MockTableColumnSettingsDto> {
  return Object.keys(source).reduce((store, tableId) => ({
    ...store,
    [tableId]: cloneTableColumnSettings(source[tableId]),
  }), {} as Record<string, MockTableColumnSettingsDto>);
}

function cloneTableColumnSettings(config: MockTableColumnSettingsDto): MockTableColumnSettingsDto {
  return JSON.parse(JSON.stringify(config)) as MockTableColumnSettingsDto;
}

function validationError(detail: string): SaveTableColumnSettingsValidationError {
  return {
    valid: false,
    response: {
      mockResponse: true,
      status: 400,
      statusText: 'Bad Request',
      body: {detail},
    },
  };
}
