import {Observable, of} from "rxjs";
import {
  CreateDatasetDto, ProductVariantsResponse,
  ProductTypesResponse, SampleDto,
  SampleTemplatesResponse, SitesOptionsResponse, MultipleOptionsResponse, BatchHistoryResponse
} from "./dataset-dtos";
import {environment} from "../../environments/environment";
import {HttpClient} from "@angular/common/http";
import {Inject, Injectable} from "@angular/core";
import {DatasetRawModel} from "./dataset-form-model";
import {tap} from "rxjs/operators";
import {SESSION_STORAGE, StorageService} from "ngx-webstorage-service";

@Injectable({
  providedIn: 'root'
})
export class DatasetService {

  private readonly sitesStorageKey: string = 'copy_material_sites';

  constructor(@Inject(SESSION_STORAGE) private storage: StorageService,
              private httpClient: HttpClient) {
  }

  public fetchSitesOptions(): Observable<SitesOptionsResponse> {
    const cached: SitesOptionsResponse | null = this.storage.get(this.sitesStorageKey);
    if (cached) return of(cached);

    const url: string = environment.apiUrl + 'api/nexus/department_list/';
    return this.httpClient.get<SitesOptionsResponse>(url).pipe(
      tap((data: SitesOptionsResponse) => this.storage.set(this.sitesStorageKey, data))
    );
  }

  public fetchProductVariants(productId: string): Observable<ProductVariantsResponse> {
    const url = environment.apiUrl + `api/nexus/product/${productId}`;
    return this.httpClient.get<ProductVariantsResponse>(url);
  }

  public fetchMultipleOptionsOnVariantChange(variantId: string): Observable<MultipleOptionsResponse> {
    const url = environment.apiUrl + `api/nexus/product_variant_selections/${variantId}`;
    return this.httpClient.get<MultipleOptionsResponse>(url);
  }

  public fetchProductTypes(): Observable<ProductTypesResponse> {
    const url = environment.apiUrl + 'mdauto/producttypes/';
    return this.httpClient.get<ProductTypesResponse>(url);
  }

  public fetchSampleTemplates(): Observable<SampleTemplatesResponse> {
    const url = environment.apiUrl + 'mdauto/sampletemplates/';
    return this.httpClient.get<any>(url);
  }

  public saveDataset(value: DatasetRawModel): Observable<any> {
    const url = environment.apiUrl + 'api/batch/create/';
    return this.httpClient.post(url, this.mapToCreateDto(value));
  }

  private mapToCreateDto(value: DatasetRawModel): CreateDatasetDto {
    const productId = Number(value.batch.product);
    if (!Number.isFinite(productId)) {
      throw new Error('Invalid product id');
    }

    return {
      title: value.batch.title,
      product: productId,
      product_type: value.batch.productType,
      product_variant: value.batch.productVariant,
      security_department_site: value.batch.site,
      inspection_type: value.batch.inspectionType,
      receive_samples: value.batch.receiveSamples,
      group_samples: value.batch.groupSamples,
      create_qc_batches: value.batch.createQcBatches,
      create_qc_methods: value.batch.createQcMethods,
      samples: value.createSamples ? this.mapToSampleDtos(value) : []
    };
  }

  private mapToSampleDtos(value: DatasetRawModel): SampleDto[] {
    return value.samples.map(sample => ({
      quantity: sample.numOfAdditionalSamples,
      receive_samples: sample.receiveSamples,
      source_label: sample.additionalSamplesSourceLabel,
      process_stage: sample.additionalSamplesProcessStage,
      template: sample.sampleTemplate,
      type: value.batch.productType,
      level: sample.level
    }));
  }

  public fetchBatchHistory(page: number = 1, pageSize: number = 30): Observable<BatchHistoryResponse> {
    const url = environment.apiUrl + `api/batch/history/?page=${page}&page_size=${pageSize}`;
    return this.httpClient.get<BatchHistoryResponse>(url);
  }

  public downloadBatchHistory(batchHistoryItemId: number): Observable<Blob> {
    const url = environment.apiUrl + `api/batch/history/${batchHistoryItemId}/download/`;
    return this.httpClient.get(url, { responseType: 'blob' });
  }
}
