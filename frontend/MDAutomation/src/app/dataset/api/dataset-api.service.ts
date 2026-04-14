import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  BatchHistoryResponse,
  CreateDatasetDto,
  MultipleOptionsResponse,
  ProductTypesResponse,
  ProductVariantsResponse,
  SampleTemplatesResponse,
  SitesOptionsResponse,
  UploadDatasetResponseDto
} from '../models/dataset.dto';

@Injectable({
  providedIn: 'root'
})
export class DatasetApiService {
  constructor(private readonly httpClient: HttpClient) {}

  fetchSitesOptions(): Observable<SitesOptionsResponse> {
    const url = `${environment.apiUrl}api/nexus/department_list/`;
    return this.httpClient.get<SitesOptionsResponse>(url);
  }

  fetchProductVariants(productId: string): Observable<ProductVariantsResponse> {
    const url = `${environment.apiUrl}api/nexus/product/${productId}`;
    return this.httpClient.get<ProductVariantsResponse>(url);
  }

  fetchMultipleOptionsOnVariantChange(variantId: string): Observable<MultipleOptionsResponse> {
    const url = `${environment.apiUrl}api/nexus/product_variant_selections/${variantId}`;
    return this.httpClient.get<MultipleOptionsResponse>(url);
  }

  fetchProductTypes(): Observable<ProductTypesResponse> {
    const url = `${environment.apiUrl}mdauto/producttypes/`;
    return this.httpClient.get<ProductTypesResponse>(url);
  }

  fetchSampleTemplates(): Observable<SampleTemplatesResponse> {
    const url = `${environment.apiUrl}mdauto/sampletemplates/`;
    return this.httpClient.get<SampleTemplatesResponse>(url);
  }

  saveDataset(payload: CreateDatasetDto): Observable<unknown> {
    const url = `${environment.apiUrl}api/batch/create/`;
    return this.httpClient.post<unknown>(url, payload);
  }

  uploadDataset(payload: FormData): Observable<UploadDatasetResponseDto> {
    const url = `${environment.apiUrl}api/batch/upload/`;
    return this.httpClient.post<UploadDatasetResponseDto>(url, payload);
  }

  fetchBatchHistory(page = 1, pageSize = 30): Observable<BatchHistoryResponse> {
    const url = `${environment.apiUrl}api/batch/history/?page=${page}&page_size=${pageSize}`;
    return this.httpClient.get<BatchHistoryResponse>(url);
  }

  downloadBatchHistory(batchHistoryItemId: number): Observable<Blob> {
    const url = `${environment.apiUrl}api/batch/history/${batchHistoryItemId}/download/`;
    return this.httpClient.get(url, { responseType: 'blob' });
  }
}

