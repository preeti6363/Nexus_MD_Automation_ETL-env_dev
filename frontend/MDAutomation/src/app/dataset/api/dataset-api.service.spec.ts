import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../../environments/environment';
import { DatasetApiService } from './dataset-api.service';
import { CreateDatasetDto } from '../models/dataset.dto';

describe('DatasetApiService', () => {
  let service: DatasetApiService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule],
      providers: [DatasetApiService]
    });

    service = TestBed.inject(DatasetApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('fetches sample templates with typed response', () => {
    service.fetchSampleTemplates().subscribe((response) => {
      expect(response.sample_templates).toEqual(['T1', 'T2']);
    });

    const request = httpMock.expectOne(`${environment.apiUrl}mdauto/sampletemplates/`);
    expect(request.request.method).toBe('GET');
    request.flush({ sample_templates: ['T1', 'T2'] });
  });

  it('posts create payload in saveDataset()', () => {
    const payload: CreateDatasetDto = {
      title: 'Batch 1',
      product: 10,
      product_type: 'PT',
      product_variant: 'PV',
      security_department_site: 'Site',
      inspection_type: 'Visual',
      receive_samples: true,
      create_qc_batches: false,
      group_qc_methods: false,
      samples: []
    };

    service.saveDataset(payload).subscribe();

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/create/`);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual(payload);
    request.flush({ id: 1 });
  });

  it('posts upload payload in uploadDataset()', () => {
    const payload = new FormData();
    payload.append('title', 'Upload title');
    payload.append('site', 'B680');
    payload.append('file', new File(['csv'], 'dataset.csv', { type: 'text/csv' }));

    service.uploadDataset(payload).subscribe((response) => {
      expect(response.dataset_run_id).toBe(164);
      expect(response.status).toBe('InProgress');
      expect(response.details).toBe('Queued 4 batches for processing');
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/upload/`);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toBe(payload);
    request.flush({ dataset_run_id: 164, status: 'InProgress', details: 'Queued 4 batches for processing' });
  });

  it('requests batch history download as blob', () => {
    service.downloadBatchHistory(123).subscribe();

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/history/123/download/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.responseType).toBe('blob');
    request.flush(new Blob());
  });

  it('passes title filter in fetchBatchHistory query params', () => {
    service.fetchBatchHistory(2, 15, { title: '  Run 42  ' }).subscribe((response) => {
      expect(response.count).toBe(0);
    });

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/batch/history/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('page')).toBe('2');
    expect(request.request.params.get('page_size')).toBe('15');
    expect(request.request.params.get('title')).toBe('Run 42');
    request.flush({ count: 0, next: null, previous: null, results: [] });
  });

  it('does not send empty title in fetchBatchHistory query params', () => {
    service.fetchBatchHistory(1, 30, { title: '   ' }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/batch/history/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('title')).toBeNull();
    request.flush({ count: 0, next: null, previous: null, results: [] });
  });

  it('passes date_from filter in fetchBatchHistory query params', () => {
    service.fetchBatchHistory(1, 30, { date_from: ' 2026-01-30 ' }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/batch/history/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('date_from')).toBe('2026-01-30');
    request.flush({ count: 0, next: null, previous: null, results: [] });
  });

  it('does not send empty date_from in fetchBatchHistory query params', () => {
    service.fetchBatchHistory(1, 30, { date_from: '   ' }).subscribe();

    const request = httpMock.expectOne((req) => req.url === `${environment.apiUrl}api/batch/history/`);
    expect(request.request.method).toBe('GET');
    expect(request.request.params.get('date_from')).toBeNull();
    request.flush({ count: 0, next: null, previous: null, results: [] });
  });

  it('propagates error for sample templates request', (done) => {
    service.fetchSampleTemplates().subscribe({
      next: () => {
        fail('Expected fetchSampleTemplates to emit error');
        done();
      },
      error: (error) => {
        expect(error.status).toBe(500);
        done();
      }
    });

    const request = httpMock.expectOne(`${environment.apiUrl}mdauto/sampletemplates/`);
    request.flush({ message: 'Server error' }, { status: 500, statusText: 'Server Error' });
  });

  it('propagates error for saveDataset request', (done) => {
    const payload: CreateDatasetDto = {
      title: 'Batch 1',
      product: 10,
      product_type: 'PT',
      product_variant: 'PV',
      security_department_site: 'Site',
      inspection_type: 'Visual',
      receive_samples: true,
      create_qc_batches: false,
      group_qc_methods: false,
      samples: []
    };

    service.saveDataset(payload).subscribe({
      next: () => {
        fail('Expected saveDataset to emit error');
        done();
      },
      error: (error) => {
        expect(error.status).toBe(400);
        done();
      }
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/create/`);
    request.flush({ message: 'Invalid payload' }, { status: 400, statusText: 'Bad Request' });
  });

  it('propagates error for uploadDataset request', (done) => {
    const payload = new FormData();
    payload.append('title', 'Upload title');
    payload.append('site', 'B680');
    payload.append('file', new File(['csv'], 'dataset.csv', { type: 'text/csv' }));

    service.uploadDataset(payload).subscribe({
      next: () => {
        fail('Expected uploadDataset to emit error');
        done();
      },
      error: (error) => {
        expect(error.status).toBe(400);
        done();
      }
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/upload/`);
    request.flush({ message: 'Invalid file' }, { status: 400, statusText: 'Bad Request' });
  });

  it('propagates error for downloadBatchHistory request', (done) => {
    service.downloadBatchHistory(123).subscribe({
      next: () => {
        fail('Expected downloadBatchHistory to emit error');
        done();
      },
      error: (error) => {
        expect(error.status).toBe(404);
        done();
      }
    });

    const request = httpMock.expectOne(`${environment.apiUrl}api/batch/history/123/download/`);
    request.error(new ProgressEvent('error'), { status: 404, statusText: 'Not Found' });
  });
});

