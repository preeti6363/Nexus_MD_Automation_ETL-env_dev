import { Pipe, PipeTransform } from '@angular/core';

@Pipe({
  name: 'objectsLike',
  standalone: true
})
export class ObjectsLikePipe implements PipeTransform {

  transform(values: string[] | null | undefined, filter: string | null | undefined): string[] {
    const list: string[] = values ?? [];
    const query: string = (filter ?? '').trim().toLowerCase();

    if (!query) {
      return list;
    }

    return list.filter((value: string) => (value ?? '').toLowerCase().includes(query));
  }
}
