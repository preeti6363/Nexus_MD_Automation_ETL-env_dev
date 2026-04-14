import { ObjectsCreated } from '../models/dataset.dto';
import { SampleWithBatch } from '../models/dataset.vm';

export function getAllSamplesWithBatch(objectsCreated: ObjectsCreated[] | null | undefined): SampleWithBatch[] {
  if (!objectsCreated?.length) {
    return [];
  }

  return objectsCreated.reduce<SampleWithBatch[]>((acc, obj) => {
    const samplesWithBatch = obj.samples.map((sample) => ({
      sample,
      batch_id: obj.batch_id
    }));

    return acc.concat(samplesWithBatch);
  }, []);
}

export function getAllBatches(objectsCreated: ObjectsCreated[] | null | undefined): string[] {
  if (!objectsCreated?.length) {
    return [];
  }

  return objectsCreated.map((obj) => obj.batch_id);
}

export function getTotalSamplesCount(objectsCreated: ObjectsCreated[] | null | undefined): number {
  if (!objectsCreated?.length) {
    return 0;
  }

  return objectsCreated.reduce((acc, obj) => acc + obj.samples.length, 0);
}

