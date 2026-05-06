export interface SampleWithBatch {
  sample: string;
  batch_id: string;
}

export interface RecentRunRowVm {
  id: number;
  title: string;
  status: string;
  createdAt: string;
  details: string;
  objectsCreated: Array<{
    batch_id: string;
    samples: string[];
  }>;
  batches: string[];
  samplesWithBatch: SampleWithBatch[];
  totalBatches: number;
  totalSamples: number;
}

