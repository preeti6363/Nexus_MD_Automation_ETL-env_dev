import {Observable, of} from "rxjs";
import {
  CreateDatasetDto, InspectionTypesResponse,
  ProductTypesResponse, SampleDto,
  SampleProcessStagesResponse,
  SampleSourceLabelsResponse, SampleTemplatesResponse, SitesOptionsResponse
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

  public fetchProductTypes(): Observable<ProductTypesResponse> {
    const url = environment.apiUrl + 'mdauto/producttypes/';
    return this.httpClient.get<ProductTypesResponse>(url);
  }

  public fetchInspectionTypes(): Observable<InspectionTypesResponse> {
    const url = environment.apiUrl + 'mdauto/inspectiontypes/';
    return this.httpClient.get<InspectionTypesResponse>(url);
  }

  public fetchSampleProcessStages(): Observable<SampleProcessStagesResponse> {
    const url = environment.apiUrl + 'mdauto/sampleprocessstages/';
    return this.httpClient.get<any>(url);
  }

  public fetchSampleSourceLabels(): Observable<SampleSourceLabelsResponse> {
    const url = environment.apiUrl + 'mdauto/samplesourcelabels/';
    return this.httpClient.get<any>(url);
  }

  public fetchSampleTemplates(): Observable<SampleTemplatesResponse> {
    const url = environment.apiUrl + 'mdauto/sampletemplates/';
    return this.httpClient.get<any>(url);
  }

  public saveDataset(value: DatasetRawModel): Observable<any> {
    const url = environment.apiUrl + 'api/batch/create/';
    console.log(value);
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
      samples: value.createSamples ? this.mapToSampleDtos(value) : []
    };
  }

  private mapToSampleDtos(value: DatasetRawModel): SampleDto[] {
    return value.samples.map(sample => ({
      quantity: sample.numOfAdditionalSamples,
      status: sample.receiveSamples ? 'Received' : 'Initial',
      source_label: sample.additionalSamplesSourceLabel,
      template: sample.sampleTemplate,
      type: value.batch.productType
    }));
  }
}
