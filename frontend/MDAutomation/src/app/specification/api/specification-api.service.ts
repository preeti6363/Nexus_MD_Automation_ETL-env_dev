import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  SecurityDepartmentPageDto,
  SpecificationDetailResponseDto,
  SpecificationEditOptionsResponseDto,
  SpecificationEditRequestDto,
  SpecificationEditResponseDto,
  SpecificationSearchQueryParams,
  SpecificationSearchResponseDto,
  SpecificationVersionResponseDto
} from '../models/specification.dto';

@Injectable({
  providedIn: 'root'
})
export class SpecificationApiService {
  private static readonly DEFAULT_PAGE = 1;
  private static readonly DEFAULT_PAGE_SIZE = 50;
  private static readonly MAX_PAGE_SIZE = 500;

  constructor(private readonly httpClient: HttpClient) {}

  searchSpecifications(
    queryParams: SpecificationSearchQueryParams = {},
    page = SpecificationApiService.DEFAULT_PAGE,
    pageSize = SpecificationApiService.DEFAULT_PAGE_SIZE
  ): Observable<SpecificationSearchResponseDto> {
    const normalizedPage = this.isPositiveInteger(page) ? page : SpecificationApiService.DEFAULT_PAGE;
    const normalizedPageSize = this.isValidPageSize(pageSize)
      ? pageSize
      : SpecificationApiService.DEFAULT_PAGE_SIZE;
    let params = new HttpParams()
      .set('page', String(normalizedPage))
      .set('page_size', String(normalizedPageSize));

    const specId = queryParams.spec_id?.trim();
    if (specId) {
      params = params.set('spec_id', specId);
    }
    const specVersion = queryParams.spec_version?.trim();
    if (specVersion) {
      params = params.set('spec_version', specVersion);
    }
    const referenceKey = queryParams.reference_key?.trim();
    if (referenceKey) {
      params = params.set('reference_key', referenceKey);
    }

    return this.httpClient.get<SpecificationSearchResponseDto>(
      `${environment.apiUrl}api/specifications/`,
      { params }
    );
  }

  getSpecification(
    specificationId: string,
    specificationVersion: string
  ): Observable<SpecificationDetailResponseDto> {
    const encodedSpecificationId = encodeURIComponent(specificationId);
    const encodedSpecificationVersion = encodeURIComponent(specificationVersion);

    return this.httpClient.get<SpecificationDetailResponseDto>(
      `${environment.apiUrl}api/specifications/${encodedSpecificationId}/${encodedSpecificationVersion}/`
    );
  }

  getSpecificationEditOptions(): Observable<SpecificationEditOptionsResponseDto> {
    return this.httpClient.get<SpecificationEditOptionsResponseDto>(
      `${environment.apiUrl}api/specifications/edit-options/`
    );
  }

  createSpecificationVersion(
    specificationId: string,
    specificationVersion: string
  ): Observable<SpecificationVersionResponseDto> {
    const encodedSpecificationId = encodeURIComponent(specificationId);
    const encodedSpecificationVersion = encodeURIComponent(specificationVersion);

    return this.httpClient.post<SpecificationVersionResponseDto>(
      `${environment.apiUrl}api/specifications/${encodedSpecificationId}/${encodedSpecificationVersion}/versions/`,
      {}
    );
  }

  updateSpecification(
    specificationId: string,
    specificationVersion: string,
    patch: SpecificationEditRequestDto
  ): Observable<SpecificationEditResponseDto> {
    const encodedSpecificationId = encodeURIComponent(specificationId);
    const encodedSpecificationVersion = encodeURIComponent(specificationVersion);

    return this.httpClient.patch<SpecificationEditResponseDto>(
      `${environment.apiUrl}api/specifications/${encodedSpecificationId}/${encodedSpecificationVersion}/`,
      patch
    );
  }

  getSecurityDepartments(search: string, offset: number, limit = 40): Observable<SecurityDepartmentPageDto> {
    const params = new HttpParams()
      .set('search', search)
      .set('offset', String(offset))
      .set('limit', String(limit));

    return this.httpClient.get<SecurityDepartmentPageDto>(
      `${environment.apiUrl}api/specifications/security-departments/`,
      { params }
    );
  }

  private isPositiveInteger(value: number): boolean {
    return Number.isInteger(value) && value > 0;
  }

  private isValidPageSize(value: number): boolean {
    return this.isPositiveInteger(value) && value <= SpecificationApiService.MAX_PAGE_SIZE;
  }
}
