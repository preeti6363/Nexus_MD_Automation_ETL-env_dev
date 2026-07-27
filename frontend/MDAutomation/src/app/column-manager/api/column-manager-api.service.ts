import {Injectable} from '@angular/core';
import {HttpClient, HttpHeaders, HttpParams} from '@angular/common/http';
import {Observable, defer, of} from 'rxjs';
import {catchError, map} from 'rxjs/operators';

import {environment} from 'src/environments/environment';

import {
  ColumnManagerColumn,
  ColumnManagerConfig,
  ColumnManagerTableId,
  TableColumnConfigDto
} from '../models/column-manager.models';
import {
  buildOrderedSavePayload,
  mapColumnManagerConfigToDto,
  mapTableColumnConfigDtoToConfig,
  normalizeColumns
} from '../utils/column-manager.mapper';
import {mergeColumnConfigs} from '../utils/column-manager-grid.utils';
import {
  COLUMN_MANAGER_USER_HEADER,
  ColumnManagerUserKeyMissingError,
  ColumnManagerUserKeyResolver
} from './column-manager-user-key.resolver';

export interface ColumnManagerApi {
  loadColumnConfig(
    tableId: ColumnManagerTableId,
    defaults: readonly ColumnManagerColumn[]
  ): Observable<ColumnManagerConfig>;

  saveColumnConfig(
    tableId: ColumnManagerTableId,
    columns: readonly ColumnManagerColumn[]
  ): Observable<ColumnManagerConfig>;

  resetColumnConfig(tableId: ColumnManagerTableId): Observable<ColumnManagerConfig>;
}

@Injectable({
  providedIn: 'root'
})
export class ColumnManagerApiService implements ColumnManagerApi {
  private readonly tableColumnSettingsUrl = `${environment.apiUrl}mdauto/table-column-settings/`;
  private readonly defaultsByTableId = new Map<ColumnManagerTableId, ColumnManagerConfig>();

  constructor(
    private httpClient: HttpClient,
    private userKeyResolver: ColumnManagerUserKeyResolver
  ) {}

  loadColumnConfig(
    tableId: ColumnManagerTableId,
    defaults: readonly ColumnManagerColumn[]
  ): Observable<ColumnManagerConfig> {
    return defer(() => {
      const normalizedDefaults = this.normalizeConfig(tableId, defaults);
      const normalizedTableId = normalizedDefaults.tableId;

      this.defaultsByTableId.set(normalizedTableId, this.cloneConfig(normalizedDefaults));

      return this.loadRemoteColumnConfig(normalizedTableId, normalizedDefaults);
    });
  }

  saveColumnConfig(
    tableId: ColumnManagerTableId,
    columns: readonly ColumnManagerColumn[]
  ): Observable<ColumnManagerConfig> {
    return defer(() => {
      const normalizedConfig = this.normalizeConfig(tableId, columns);
      const normalizedTableId = normalizedConfig.tableId;
      const dto = mapColumnManagerConfigToDto(normalizedConfig);

      return this.httpClient.put<TableColumnConfigDto>(
        this.tableColumnSettingsUrl,
        dto,
        this.createRequestOptions(normalizedTableId)
      ).pipe(
        map((savedDto) => this.mergeConfigWithDefaults(
          mapTableColumnConfigDtoToConfig(savedDto),
          normalizedConfig,
          normalizedTableId
        ))
      );
    });
  }

  resetColumnConfig(tableId: ColumnManagerTableId): Observable<ColumnManagerConfig> {
    return defer(() => {
      const normalizedTableId = this.normalizeTableId(tableId);
      const resetDto: TableColumnConfigDto = {
        table_id: normalizedTableId,
        columns: []
      };

      return this.httpClient.put<TableColumnConfigDto>(
        this.tableColumnSettingsUrl,
        resetDto,
        this.createRequestOptions(normalizedTableId)
      ).pipe(
        map(() => this.cloneConfig(this.getDefaultsConfig(normalizedTableId)))
      );
    });
  }

  private normalizeConfig(
    tableId: ColumnManagerTableId,
    columns: readonly ColumnManagerColumn[]
  ): ColumnManagerConfig {
    return buildOrderedSavePayload(tableId, columns);
  }

  private normalizeTableId(tableId: ColumnManagerTableId): ColumnManagerTableId {
    return this.normalizeConfig(tableId, []).tableId;
  }

  private cloneConfig(config: ColumnManagerConfig): ColumnManagerConfig {
    const normalizedConfig = buildOrderedSavePayload(config.tableId, config.columns);

    return {
      ...normalizedConfig,
      ...(typeof config.version === 'number' ? { version: config.version } : {}),
      ...(config.updatedAt ? { updatedAt: config.updatedAt } : {})
    };
  }

  private loadRemoteColumnConfig(
    tableId: ColumnManagerTableId,
    defaults: ColumnManagerConfig
  ): Observable<ColumnManagerConfig> {
    return defer(() => this.httpClient.get<TableColumnConfigDto>(
      this.tableColumnSettingsUrl,
      this.createRequestOptions(tableId)
    )).pipe(
      map((dto) => {
        const remoteConfig = mapTableColumnConfigDtoToConfig(dto);
        return this.mergeConfigWithDefaults(remoteConfig, defaults, tableId);
      }),
      catchError(() => of(this.cloneConfig(defaults)))
    );
  }

  private getDefaultsConfig(tableId: ColumnManagerTableId): ColumnManagerConfig {
    const defaults = this.defaultsByTableId.get(tableId);

    return defaults
      ? defaults
      : {
        tableId,
        columns: []
      };
  }

  private mergeConfigWithDefaults(
    config: ColumnManagerConfig,
    defaults: ColumnManagerConfig,
    tableId: ColumnManagerTableId
  ): ColumnManagerConfig {
    const mergedColumns = normalizeColumns(mergeColumnConfigs(config.columns, defaults.columns));

    return this.cloneConfig({
      ...config,
      tableId,
      columns: mergedColumns,
    });
  }

  private createTableIdParams(tableId: ColumnManagerTableId): HttpParams {
    return new HttpParams().set('tableid', tableId);
  }

  private createRequestOptions(tableId: ColumnManagerTableId): { params: HttpParams; headers: HttpHeaders } {
    const userKey = this.userKeyResolver.resolveUserKey();

    if (!userKey) {
      throw new ColumnManagerUserKeyMissingError();
    }

    return {
      params: this.createTableIdParams(tableId),
      headers: new HttpHeaders({
        [COLUMN_MANAGER_USER_HEADER]: userKey
      })
    };
  }
}
