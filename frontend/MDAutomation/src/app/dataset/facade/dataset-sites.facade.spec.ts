import { SESSION_STORAGE } from 'ngx-webstorage-service';
import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { DatasetApiService } from '../api/dataset-api.service';
import { DatasetSitesFacade } from './dataset-sites.facade';

describe('DatasetSitesFacade', () => {
  let facade: DatasetSitesFacade;
  let datasetApiService: jasmine.SpyObj<DatasetApiService>;
  let storage: jasmine.SpyObj<{ get: (key: string) => unknown; set: (key: string, value: unknown) => void }>;

  beforeEach(() => {
    datasetApiService = jasmine.createSpyObj<DatasetApiService>('DatasetApiService', ['fetchSitesOptions']);
    storage = jasmine.createSpyObj('StorageService', ['get', 'set']);

    TestBed.configureTestingModule({
      providers: [
        DatasetSitesFacade,
        { provide: DatasetApiService, useValue: datasetApiService },
        { provide: SESSION_STORAGE, useValue: storage }
      ]
    });

    facade = TestBed.inject(DatasetSitesFacade);
  });

  it('returns cached sites when available', () => {
    storage.get.and.returnValue({ result: ['Cached Site'] });

    facade.fetchSitesOptionsWithCache().subscribe((response) => {
      expect(response.result).toEqual(['Cached Site']);
    });

    expect(datasetApiService.fetchSitesOptions).not.toHaveBeenCalled();
  });

  it('fetches and caches sites when cache is empty', () => {
    storage.get.and.returnValue(undefined);
    datasetApiService.fetchSitesOptions.and.returnValue(of({ result: ['B680'] }));

    facade.fetchSitesOptionsWithCache().subscribe((response) => {
      expect(response.result).toEqual(['B680']);
    });

    expect(datasetApiService.fetchSitesOptions).toHaveBeenCalled();
    expect(storage.set).toHaveBeenCalledWith('copy_material_sites', { result: ['B680'] });
  });
});

