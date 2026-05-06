import { of, Subject, throwError } from 'rxjs';

import { DatasetApiService } from '../api/dataset-api.service';
import { ToastService } from '../../shared/toast/toast.service';
import { RecentRunsFacade } from './recent-runs.facade';
import { BatchHistoryResponse } from '../models/dataset.dto';

function latestValue<T>(stream$: { subscribe: (callback: (value: T) => void) => { unsubscribe: () => void } }): T {
  let captured: T;
  const subscription = stream$.subscribe((value: T) => {
    captured = value;
  });
  subscription.unsubscribe();
  return captured as T;
}

describe('RecentRunsFacade', () => {
  let datasetApiService: jasmine.SpyObj<DatasetApiService>;
  let toastService: jasmine.SpyObj<ToastService>;
  let facade: RecentRunsFacade;
  let destroy$: Subject<void>;

  const historyResponse: BatchHistoryResponse = {
    count: 1,
    next: null,
    previous: null,
    results: [
      {
        id: 10,
        title: 'Run 10',
        created_at: '2026-04-09T12:00:00Z',
        batch: 'Batch-A',
        status: 'success',
        objects_created: [{ batch_id: 'B-1', samples: ['S1', 'S2'] }],
        details: 'ok'
      }
    ]
  };

  beforeEach(() => {
    datasetApiService = jasmine.createSpyObj<DatasetApiService>('DatasetApiService', ['fetchBatchHistory', 'downloadBatchHistory']);
    toastService = jasmine.createSpyObj<ToastService>('ToastService', ['showError']);
    facade = new RecentRunsFacade(datasetApiService, toastService);
    destroy$ = new Subject<void>();
  });

  it('loads first page during init()', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));

    facade.init(destroy$);

    expect(datasetApiService.fetchBatchHistory).toHaveBeenCalledWith(
      1,
      30,
      jasmine.objectContaining({ title: '', date_from: jasmine.any(String) })
    );
    expect(latestValue(facade.totalRecords$)).toBe(1);
    expect(latestValue(facade.runs$)[0].totalSamples).toBe(2);
    expect(latestValue(facade.loading$)).toBe(false);
  });

  it('loads computed page when paginator changes', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));
    facade.init(destroy$);

    facade.onPageChange({ first: 30, rows: 15 });

    expect(datasetApiService.fetchBatchHistory).toHaveBeenCalledWith(
      3,
      15,
      jasmine.objectContaining({ title: '', date_from: jasmine.any(String) })
    );
    expect(latestValue(facade.first$)).toBe(30);
    expect(latestValue(facade.rows$)).toBe(15);
  });

  it('keeps data from latest request when page changes quickly', () => {
    const firstPage$ = new Subject<BatchHistoryResponse>();
    const secondPage$ = new Subject<BatchHistoryResponse>();

    const firstResponse: BatchHistoryResponse = {
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id: 1,
          title: 'Run 1',
          created_at: '2026-04-09T10:00:00Z',
          batch: 'Batch-1',
          status: 'success',
          objects_created: [],
          details: 'page-1'
        }
      ]
    };

    const secondResponse: BatchHistoryResponse = {
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id: 2,
          title: 'Run 2',
          created_at: '2026-04-09T11:00:00Z',
          batch: 'Batch-2',
          status: 'success',
          objects_created: [],
          details: 'page-2'
        }
      ]
    };

    datasetApiService.fetchBatchHistory.and.returnValues(firstPage$, secondPage$);

    facade.init(destroy$);
    facade.onPageChange({ first: 30, rows: 15 });

    firstPage$.next(firstResponse);
    firstPage$.complete();

    secondPage$.next(secondResponse);
    secondPage$.complete();

    expect(datasetApiService.fetchBatchHistory.calls.argsFor(0)).toEqual([
      1,
      30,
      jasmine.objectContaining({ title: '', date_from: jasmine.any(String) })
    ]);
    expect(datasetApiService.fetchBatchHistory.calls.argsFor(1)).toEqual([
      3,
      15,
      jasmine.objectContaining({ title: '', date_from: jasmine.any(String) })
    ]);
    expect(latestValue(facade.runs$)[0].id).toBe(2);
    expect(latestValue(facade.loading$)).toBe(false);
  });

  it('shows error and resets loading on fetch failure', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(throwError({ message: 'Boom' }));

    facade.init(destroy$);

    expect(toastService.showError).toHaveBeenCalledWith('Unexpected error: Boom');
    expect(latestValue(facade.loading$)).toBe(false);
  });

  it('applies title filter, trims input and resets paginator to first page', () => {
    jasmine.clock().install();
    try {
      datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));
      facade.init(destroy$);
      facade.onPageChange({ first: 30, rows: 15 });

      facade.onTitleFilterChange('  Run 10  ');
      jasmine.clock().tick(450);

      expect(datasetApiService.fetchBatchHistory.calls.mostRecent().args).toEqual([
        1,
        15,
        jasmine.objectContaining({ title: 'Run 10', date_from: jasmine.any(String) })
      ]);
      expect(latestValue(facade.first$)).toBe(0);
      expect(latestValue(facade.titleFilter$)).toBe('Run 10');
    } finally {
      jasmine.clock().uninstall();
    }
  });

  it('omits date_from when scope is set to show all', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));
    facade.init(destroy$);

    facade.onDateScopeChange('all');

    expect(datasetApiService.fetchBatchHistory.calls.mostRecent().args).toEqual([1, 30, { title: '' }]);
    expect(latestValue(facade.first$)).toBe(0);
    expect(latestValue(facade.dateScope$)).toBe('all');
  });

  it('sends date_from in YYYY-MM-DD format for recent scope', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));

    facade.init(destroy$);

    const [, , queryParams] = datasetApiService.fetchBatchHistory.calls.mostRecent().args as [number, number, { date_from?: string }];
    expect(queryParams.date_from).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it('reloads current data on manual refresh', () => {
    datasetApiService.fetchBatchHistory.and.returnValue(of(historyResponse));
    facade.init(destroy$);
    const initialCalls = datasetApiService.fetchBatchHistory.calls.count();

    facade.refresh();

    expect(datasetApiService.fetchBatchHistory.calls.count()).toBe(initialCalls + 1);
  });

  it('downloads run file on success', () => {
    datasetApiService.downloadBatchHistory.and.returnValue(of(new Blob(['csv'])));
    const createObjectURLSpy = spyOn(window.URL, 'createObjectURL').and.returnValue('blob:url');
    const revokeObjectURLSpy = spyOn(window.URL, 'revokeObjectURL').and.stub();
    const clickSpy = jasmine.createSpy('click');
    spyOn(document, 'createElement').and.returnValue({
      href: '',
      download: '',
      click: clickSpy
    } as unknown as HTMLAnchorElement);

    facade.downloadRun(99);

    expect(datasetApiService.downloadBatchHistory).toHaveBeenCalledWith(99);
    expect(createObjectURLSpy).toHaveBeenCalled();
    expect(clickSpy).toHaveBeenCalled();
    expect(revokeObjectURLSpy).toHaveBeenCalled();
  });

  it('shows error when download fails', () => {
    datasetApiService.downloadBatchHistory.and.returnValue(throwError({ status: 500 }));

    facade.downloadRun(99);

    expect(toastService.showError).toHaveBeenCalledWith('Failed to download file');
  });
});

