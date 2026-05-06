import { toCreateDatasetDto, toSampleDtos } from './dataset.mapper';
import { DatasetRawModel } from './dataset-form.model';

describe('dataset.mapper', () => {
  const validRawModel = {
    batch: {
      title: 'Batch 001',
      product: '123',
      productType: 'PT1',
      productVariant: 'PV1',
      inspectionType: 'Visual',
      site: 'Site-A',
      receiveSamples: true,
      createQcBatches: true,
      groupQcMethods: false
    },
    createSamples: true,
    samples: [
      {
        numOfAdditionalSamples: 2,
        additionalSamplesProcessStage: 'Stage-1',
        additionalSamplesSourceLabel: 'SRC-1',
        receiveSamples: true,
        sampleTemplate: 'Template-A',
        level: 'L1'
      }
    ]
  } as DatasetRawModel;

  it('maps raw form model to create dto', () => {
    const dto = toCreateDatasetDto(validRawModel);

    expect(dto.product).toBe(123);
    expect(dto.product_type).toBe('PT1');
    expect(dto.samples).toEqual([
      {
        quantity: 2,
        receive_samples: true,
        source_label: 'SRC-1',
        process_stage: 'Stage-1',
        template: 'Template-A',
        type: 'PT1',
        level: 'L1'
      }
    ]);
  });

  it('returns empty samples when createSamples is false', () => {
    const dto = toCreateDatasetDto({ ...validRawModel, createSamples: false, samples: [] });

    expect(dto.samples).toEqual([]);
  });

  it('throws when product is not numeric', () => {
    const invalidRawModel = {
      ...validRawModel,
      batch: { ...validRawModel.batch, product: 'invalid' }
    } as DatasetRawModel;

    expect(() => toCreateDatasetDto(invalidRawModel)).toThrowError('Invalid product id');
  });

  it('maps samples as pure transformation', () => {
    const samples = toSampleDtos(validRawModel);

    expect(samples.length).toBe(1);
    expect(samples[0].process_stage).toBe('Stage-1');
  });
});

