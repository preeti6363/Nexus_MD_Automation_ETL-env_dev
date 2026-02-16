import { Pipe, PipeTransform } from '@angular/core';
import { SampleWithBatch } from './recent-runs/recent-runs.component';

@Pipe({
  name: 'objectsLike',
  standalone: true
})
export class ObjectsLikePipe implements PipeTransform {

  transform(
    values: SampleWithBatch[] | null | undefined,
    filter: string | null | undefined,
    selectedBatch: string | null | undefined
  ): SampleWithBatch[] {
    let list: SampleWithBatch[] = values ?? [];
    const query: string = (filter ?? '').trim().toLowerCase();

    // Filter by selected batch
    if (selectedBatch) {
      list = list.filter((item: SampleWithBatch) => item.batch_id === selectedBatch);
    }

    // Filter by search query
    if (query) {
      list = list.filter((item: SampleWithBatch) =>
        (item.sample ?? '').toLowerCase().includes(query)
      );
    }

    return list;
  }
}
