import { BatchHistoryItem, BatchHistoryResponse } from './dataset.dto';
import { RecentRunRowVm } from './dataset.vm';
import { getAllBatches, getAllSamplesWithBatch, getTotalSamplesCount } from '../utils/recent-runs-table.utils';

export interface RecentRunsPageVm {
  rows: RecentRunRowVm[];
  totalRecords: number;
}

export function mapBatchHistoryItemToVm(item: BatchHistoryItem): RecentRunRowVm {
  const objectsCreated = item.objects_created ?? [];
  const batches = getAllBatches(objectsCreated);
  const samplesWithBatch = getAllSamplesWithBatch(objectsCreated);
  const totalSamples = getTotalSamplesCount(objectsCreated);

  return {
    id: item.id,
    title: item.title,
    createdAt: item.created_at,
    status: item.status,
    details: item.details,
    objectsCreated,
    batches,
    samplesWithBatch,
    totalBatches: batches.length,
    totalSamples
  };
}

export function mapBatchHistoryResponseToVm(response: BatchHistoryResponse): RecentRunsPageVm {
  return {
    rows: (response.results ?? []).map(mapBatchHistoryItemToVm),
    totalRecords: response.count ?? 0
  };
}

