import { CreateDatasetDto, SampleDto } from './dataset.dto';
import { DatasetRawModel } from './dataset-form.model';

export function toCreateDatasetDto(value: DatasetRawModel, userId: string): CreateDatasetDto {
  const productId = Number(value.batch.product);
  if (!Number.isFinite(productId)) {
    throw new Error('Invalid product id');
  }

  return {
    user_id: userId,
    title: value.batch.title,
    product: productId,
    product_type: value.batch.productType,
    product_variant: value.batch.productVariant,
    security_department_site: value.batch.site,
    inspection_type: value.batch.inspectionType,
    receive_samples: value.batch.receiveSamples,
    create_qc_batches: value.batch.createQcBatches,
    group_qc_methods: value.batch.groupQcMethods,
    samples: value.createSamples ? toSampleDtos(value) : []
  };
}

export function toSampleDtos(value: DatasetRawModel): SampleDto[] {
  return value.samples.map((sample) => ({
    quantity: sample.numOfAdditionalSamples,
    receive_samples: sample.receiveSamples,
    source_label: sample.additionalSamplesSourceLabel,
    process_stage: sample.additionalSamplesProcessStage,
    template: sample.sampleTemplate,
    type: value.batch.productType,
    level: sample.level
  }));
}

