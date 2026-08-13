import {Injectable} from '@angular/core';
import {HttpClient, HttpHeaders, HttpParams} from '@angular/common/http';
import {EMPTY, Observable, concat, defer, of} from 'rxjs';
import {catchError, filter, map} from 'rxjs/operators';

import {environment} from 'src/environments/environment';

import {
  ColumnManagerColumn,
  ColumnManagerConfig,
  ColumnManagerTableId,
  TableColumnConfigDto,
  TableColumnConfigListDto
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

  prefetchAllColumnConfigs(): Observable<void>;
}

@Injectable({
  providedIn: 'root'
})
export class ColumnManagerApiService implements ColumnManagerApi {
  private readonly tableColumnSettingsUrl = `${environment.apiUrl}mdauto/table-column-settings/`;
  private readonly tableColumnSettingsAllUrl = `${environment.apiUrl}mdauto/table-column-settings/all/`;
  private readonly defaultsByTableId = new Map<ColumnManagerTableId, ColumnManagerConfig>();

  /**
   * In-memory cache of raw transport DTOs, isolated per resolved `userKey`. The cache
   * intentionally stores DTOs rather than merged configs so that the current host defaults
   * (label, canHide, metadata, column catalog) are always applied through `mergeConfigWithDefaults`
   * on read, instead of freezing a stale merge from whichever host loaded first.
   */
  private rawConfigCacheByTableId = new Map<ColumnManagerTableId, TableColumnConfigDto>();
  private tableCacheRevisionByTableId = new Map<ColumnManagerTableId, number>();
  private cachedUserKey: string | null = null;
  private cacheRevision = 0;
  private userSessionRevision = 0;
  private requestSequence = 0;
  private latestPrefetchRequestId = 0;
  private readonly latestWriteRequestIdByTableId = new Map<ColumnManagerTableId, number>();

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
      const userKey = this.syncCacheForCurrentUser();
      const userSessionRevision = this.userSessionRevision;
      const tableCacheRevision = this.getTableCacheRevision(normalizedTableId);

      const cachedDto = this.rawConfigCacheByTableId.get(normalizedTableId);

      if (!cachedDto) {
        return this.loadRemoteColumnConfig(
          normalizedTableId,
          normalizedDefaults,
          userKey,
          userSessionRevision,
          tableCacheRevision
        );
      }

      return this.loadColumnConfigFromCacheThenSync(
        normalizedTableId,
        normalizedDefaults,
        cachedDto,
        userKey,
        userSessionRevision,
        tableCacheRevision
      );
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

      const userKey = this.syncCacheForCurrentUser();
      const userSessionRevision = this.userSessionRevision;
      const writeRequestId = this.beginWriteRequest(normalizedTableId);

      return this.httpClient.put<TableColumnConfigDto>(
        this.tableColumnSettingsUrl,
        dto,
        this.createRequestOptions(normalizedTableId, userKey)
      ).pipe(
        map((savedDto) => {
          const normalizedDto = this.normalizeDto(savedDto, normalizedTableId);

          if (this.isCurrentWriteRequest(
            normalizedTableId,
            writeRequestId,
            userKey,
            userSessionRevision
          )) {
            this.cacheDto(normalizedDto);
          }

          const effectiveDto = this.getCurrentUserCachedDto(
            normalizedTableId,
            userKey,
            userSessionRevision
          ) || normalizedDto;

          return this.mergeConfigWithDefaults(
            mapTableColumnConfigDtoToConfig(effectiveDto),
            normalizedConfig,
            normalizedTableId
          );
        })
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

      const userKey = this.syncCacheForCurrentUser();
      const userSessionRevision = this.userSessionRevision;
      const writeRequestId = this.beginWriteRequest(normalizedTableId);

      return this.httpClient.put<TableColumnConfigDto>(
        this.tableColumnSettingsUrl,
        resetDto,
        this.createRequestOptions(normalizedTableId, userKey)
      ).pipe(
        map((savedDto) => {
          const normalizedDto = this.normalizeDto(savedDto, normalizedTableId);

          if (this.isCurrentWriteRequest(
            normalizedTableId,
            writeRequestId,
            userKey,
            userSessionRevision
          )) {
            this.cacheDto(normalizedDto);
          }

          const currentCachedDto = this.getCurrentUserCachedDto(
            normalizedTableId,
            userKey,
            userSessionRevision
          );

          if (currentCachedDto && currentCachedDto.columns.length > 0) {
            return this.mergeConfigWithDefaults(
              mapTableColumnConfigDtoToConfig(currentCachedDto),
              this.getDefaultsConfig(normalizedTableId),
              normalizedTableId
            );
          }

          return this.cloneConfig(this.getDefaultsConfig(normalizedTableId));
        })
      );
    });
  }

  /**
   * Loads every saved `TableColumnConfigDto` for the current `userKey` in a single bulk request
   * and replaces the in-memory cache with the response. Intended to run once, right after the
   * user is established (e.g. on Home), so later `loadColumnConfig(...)` calls can emit a cached
   * result immediately instead of waiting on a per-table round trip.
   */
  prefetchAllColumnConfigs(): Observable<void> {
    return defer(() => {
      const userKey = this.syncCacheForCurrentUser();
      const userSessionRevision = this.userSessionRevision;
      const tableRevisionsAtStart = new Map(this.tableCacheRevisionByTableId);
      const requestId = ++this.requestSequence;
      this.latestPrefetchRequestId = requestId;

      return this.httpClient.get<TableColumnConfigListDto>(
        this.tableColumnSettingsAllUrl,
        this.createUserHeaderRequestOptions(userKey)
      ).pipe(
        map((response) => {
          if (requestId !== this.latestPrefetchRequestId
            || !this.isCurrentUserRequest(userKey, userSessionRevision)) {
            return;
          }

          this.replaceCacheWithBulkResponse(response, tableRevisionsAtStart);
        })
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
    defaults: ColumnManagerConfig,
    userKey: string | null,
    userSessionRevision: number,
    tableCacheRevision: number
  ): Observable<ColumnManagerConfig> {
    return defer(() => this.httpClient.get<TableColumnConfigDto>(
      this.tableColumnSettingsUrl,
      this.createRequestOptions(tableId, userKey)
    )).pipe(
      map((dto) => {
        if (!this.isCurrentUserRequest(userKey, userSessionRevision)) {
          return null;
        }

        const normalizedDto = this.normalizeDto(dto, tableId);

        if (this.isCurrentReadRequest(
          tableId,
          tableCacheRevision,
          userKey,
          userSessionRevision
        )) {
          this.cacheDto(normalizedDto);
          return this.mergeConfigWithDefaults(
            mapTableColumnConfigDtoToConfig(normalizedDto),
            defaults,
            tableId
          );
        }

        const currentCachedDto = this.getCurrentUserCachedDto(tableId, userKey, userSessionRevision);
        return currentCachedDto
          ? this.mergeConfigWithDefaults(
            mapTableColumnConfigDtoToConfig(currentCachedDto),
            defaults,
            tableId
          )
          : this.cloneConfig(defaults);
      }),
      filter((config): config is ColumnManagerConfig => config !== null),
      catchError(() => {
        const currentCachedDto = this.getCurrentUserCachedDto(tableId, userKey, userSessionRevision);

        if (currentCachedDto) {
          return of(this.mergeConfigWithDefaults(
            mapTableColumnConfigDtoToConfig(currentCachedDto),
            defaults,
            tableId
          ));
        }

        return this.isCurrentUserRequest(userKey, userSessionRevision)
          ? of(this.cloneConfig(defaults))
          : EMPTY;
      })
    );
  }

  /**
   * Cache-then-sync sequence: emits the cached DTO merged with current host defaults immediately,
   * then synchronizes with the per-table endpoint. The synced result is only emitted when the
   * effective column layout actually changed, so a sync that only bumps `version`/`updated_at`
   * does not trigger a redundant grid repaint. A sync error is swallowed so the cached result
   * stands; it is not surfaced as an observable error.
   */
  private loadColumnConfigFromCacheThenSync(
    tableId: ColumnManagerTableId,
    defaults: ColumnManagerConfig,
    cachedDto: TableColumnConfigDto,
    userKey: string | null,
    userSessionRevision: number,
    tableCacheRevision: number
  ): Observable<ColumnManagerConfig> {
    const cachedConfig = this.mergeConfigWithDefaults(
      mapTableColumnConfigDtoToConfig(cachedDto),
      defaults,
      tableId
    );

    const syncedConfig$ = defer(() => this.httpClient.get<TableColumnConfigDto>(
      this.tableColumnSettingsUrl,
      this.createRequestOptions(tableId, userKey)
    )).pipe(
      map((dto) => {
        const normalizedDto = this.normalizeDto(dto, tableId);

        if (!this.isCurrentReadRequest(
          tableId,
          tableCacheRevision,
          userKey,
          userSessionRevision
        )) {
          return cachedConfig;
        }

        this.cacheDto(normalizedDto);
        return this.mergeConfigWithDefaults(mapTableColumnConfigDtoToConfig(normalizedDto), defaults, tableId);
      }),
      filter((syncedConfig) => !this.hasSameEffectiveColumns(syncedConfig.columns, cachedConfig.columns)),
      map((syncedConfig) => this.cloneConfig(syncedConfig)),
      catchError(() => EMPTY)
    );

    return concat(of(this.cloneConfig(cachedConfig)), syncedConfig$);
  }

  private replaceCacheWithBulkResponse(
    response: TableColumnConfigListDto,
    tableRevisionsAtStart: ReadonlyMap<ColumnManagerTableId, number>
  ): void {
    if (!response || !Array.isArray(response.settings)) {
      throw new Error('Invalid Column Manager bulk response.');
    }

    const bulkCache = new Map<ColumnManagerTableId, TableColumnConfigDto>();

    response.settings.forEach((dto) => {
      const normalizedConfig = this.validateAndMapDto(dto);
      const tableId = normalizedConfig.tableId;

      if (bulkCache.has(tableId)) {
        throw new Error(`Duplicate table id in Column Manager bulk response: ${tableId}`);
      }

      bulkCache.set(tableId, mapColumnManagerConfigToDto(normalizedConfig));
    });

    const nextCache = new Map<ColumnManagerTableId, TableColumnConfigDto>();
    const preservedTableIds = new Set<ColumnManagerTableId>();

    bulkCache.forEach((dto, tableId) => {
      if (this.wasTableCacheChangedAfter(tableId, tableRevisionsAtStart)) {
        const currentDto = this.rawConfigCacheByTableId.get(tableId);

        if (currentDto) {
          nextCache.set(tableId, currentDto);
          preservedTableIds.add(tableId);
        }
        return;
      }

      nextCache.set(tableId, dto);
    });

    this.rawConfigCacheByTableId.forEach((dto, tableId) => {
      if (!bulkCache.has(tableId) && this.wasTableCacheChangedAfter(tableId, tableRevisionsAtStart)) {
        nextCache.set(tableId, dto);
        preservedTableIds.add(tableId);
      }
    });

    this.rawConfigCacheByTableId = nextCache;
    this.cacheRevision += 1;
    this.tableCacheRevisionByTableId = new Map(
      Array.from(nextCache.keys()).map(tableId => [
        tableId,
        preservedTableIds.has(tableId)
          ? this.getTableCacheRevision(tableId)
          : this.cacheRevision
      ])
    );
  }

  private wasTableCacheChangedAfter(
    tableId: ColumnManagerTableId,
    tableRevisionsAtStart: ReadonlyMap<ColumnManagerTableId, number>
  ): boolean {
    return this.getTableCacheRevision(tableId) !== (tableRevisionsAtStart.get(tableId) || 0);
  }

  private normalizeDto(
    dto: TableColumnConfigDto,
    expectedTableId: ColumnManagerTableId
  ): TableColumnConfigDto {
    const normalizedConfig = this.validateAndMapDto(dto);

    if (normalizedConfig.tableId !== expectedTableId) {
      throw new Error(`Column Manager response table id must match requested table id: ${expectedTableId}`);
    }

    return mapColumnManagerConfigToDto(normalizedConfig);
  }

  private validateAndMapDto(dto: TableColumnConfigDto): ColumnManagerConfig {
    if (!dto || !Array.isArray(dto.columns)) {
      throw new Error('Column Manager response columns must be an array.');
    }

    dto.columns.forEach((column, index) => {
      if (!column
        || typeof column.column_name !== 'string'
        || typeof column.column_label !== 'string'
        || typeof column.hidden !== 'boolean'
        || !Number.isInteger(column.order_num)
        || column.order_num < 0) {
        throw new Error(`Invalid Column Manager response column at index ${index}.`);
      }
    });

    return mapTableColumnConfigDtoToConfig(dto);
  }

  private cacheDto(dto: TableColumnConfigDto): void {
    this.cacheRevision += 1;
    this.rawConfigCacheByTableId.set(dto.table_id, dto);
    this.tableCacheRevisionByTableId.set(dto.table_id, this.cacheRevision);
  }

  private syncCacheForCurrentUser(): string | null {
    const userKey = this.userKeyResolver.resolveUserKey();

    if (userKey !== this.cachedUserKey) {
      this.rawConfigCacheByTableId = new Map<ColumnManagerTableId, TableColumnConfigDto>();
      this.tableCacheRevisionByTableId = new Map<ColumnManagerTableId, number>();
      this.latestWriteRequestIdByTableId.clear();
      this.cachedUserKey = userKey;
      this.cacheRevision += 1;
      this.userSessionRevision += 1;
    }

    return userKey;
  }

  private getTableCacheRevision(tableId: ColumnManagerTableId): number {
    return this.tableCacheRevisionByTableId.get(tableId) || 0;
  }

  private beginWriteRequest(tableId: ColumnManagerTableId): number {
    const requestId = ++this.requestSequence;
    this.latestWriteRequestIdByTableId.set(tableId, requestId);
    return requestId;
  }

  private isCurrentReadRequest(
    tableId: ColumnManagerTableId,
    tableCacheRevision: number,
    userKey: string | null,
    userSessionRevision: number
  ): boolean {
    return this.isCurrentUserRequest(userKey, userSessionRevision)
      && this.getTableCacheRevision(tableId) === tableCacheRevision;
  }

  private isCurrentWriteRequest(
    tableId: ColumnManagerTableId,
    requestId: number,
    userKey: string | null,
    userSessionRevision: number
  ): boolean {
    return this.isCurrentUserRequest(userKey, userSessionRevision)
      && this.latestWriteRequestIdByTableId.get(tableId) === requestId;
  }

  private isCurrentUserRequest(userKey: string | null, userSessionRevision: number): boolean {
    return userSessionRevision === this.userSessionRevision
      && userKey === this.cachedUserKey
      && userKey === this.userKeyResolver.resolveUserKey();
  }

  private getCurrentUserCachedDto(
    tableId: ColumnManagerTableId,
    userKey: string | null,
    userSessionRevision: number
  ): TableColumnConfigDto | undefined {
    return this.isCurrentUserRequest(userKey, userSessionRevision)
      ? this.rawConfigCacheByTableId.get(tableId)
      : undefined;
  }

  private hasSameEffectiveColumns(
    a: readonly ColumnManagerColumn[],
    b: readonly ColumnManagerColumn[]
  ): boolean {
    return JSON.stringify(a) === JSON.stringify(b);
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

  private resolveUserKeyOrThrow(): string {
    const userKey = this.userKeyResolver.resolveUserKey();

    if (!userKey) {
      throw new ColumnManagerUserKeyMissingError();
    }

    return userKey;
  }

  private createRequestOptions(
    tableId: ColumnManagerTableId,
    userKey: string | null
  ): { params: HttpParams; headers: HttpHeaders } {
    return {
      params: this.createTableIdParams(tableId),
      headers: new HttpHeaders({
        [COLUMN_MANAGER_USER_HEADER]: userKey || this.resolveUserKeyOrThrow()
      })
    };
  }

  private createUserHeaderRequestOptions(userKey: string | null): { headers: HttpHeaders } {
    return {
      headers: new HttpHeaders({
        [COLUMN_MANAGER_USER_HEADER]: userKey || this.resolveUserKeyOrThrow()
      })
    };
  }
}
