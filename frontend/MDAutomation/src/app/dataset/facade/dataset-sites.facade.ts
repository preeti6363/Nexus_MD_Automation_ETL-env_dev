import { Inject, Injectable } from '@angular/core';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { Observable, of } from 'rxjs';
import { tap } from 'rxjs/operators';

import { DatasetApiService } from '../api/dataset-api.service';
import { SitesOptionsResponse } from '../models/dataset.dto';

@Injectable({
  providedIn: 'root'
})
export class DatasetSitesFacade {
  private readonly sitesStorageKey = 'copy_material_sites';

  constructor(
    private readonly datasetApiService: DatasetApiService,
    @Inject(SESSION_STORAGE) private readonly storage: StorageService
  ) {}

  fetchSitesOptionsWithCache(): Observable<SitesOptionsResponse> {
    const cached = this.storage.get(this.sitesStorageKey) as SitesOptionsResponse | undefined;
    if (cached) {
      return of(cached);
    }

    return this.datasetApiService.fetchSitesOptions().pipe(
      tap((data: SitesOptionsResponse) => this.storage.set(this.sitesStorageKey, data))
    );
  }
}

