import { Component, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, NavigationEnd, Router } from '@angular/router';
import { TabViewModule } from 'primeng/tabview';
import { Subject } from 'rxjs';
import { filter, takeUntil } from 'rxjs/operators';

import { CreateDatasetComponent } from '../../create-dataset/create-dataset/create-dataset.component';
import { UploadDatasetComponent } from '../../upload-dataset/upload-dataset/upload-dataset.component';
import { DatasetContainerComponent } from '../dataset-container/dataset-container.component';

@Component({
  selector: 'app-dataset-tabs',
  standalone: true,
  imports: [TabViewModule, DatasetContainerComponent, CreateDatasetComponent, UploadDatasetComponent],
  templateUrl: './dataset-tabs.component.html',
  styleUrl: './dataset-tabs.component.scss'
})
export class DatasetTabsComponent implements OnInit, OnDestroy {
  private readonly tabSegments: string[] = ['create', 'upload'];
  private readonly destroy$ = new Subject<void>();

  activeTabIndex = 0;

  constructor(
    private readonly router: Router,
    private readonly route: ActivatedRoute
  ) {}

  ngOnInit(): void {
    this.syncTabWithUrl(this.router.url);

    this.router.events
      .pipe(
        filter((event): event is NavigationEnd => event instanceof NavigationEnd),
        takeUntil(this.destroy$)
      )
      .subscribe((event: NavigationEnd) => this.syncTabWithUrl(event.urlAfterRedirects));
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }

  onTabChange(index: number): void {
    const segment = this.tabSegments[index];
    if (!segment || this.getTabIndexFromUrl(this.router.url) === index) {
      return;
    }

    this.router.navigate(['../', segment], { relativeTo: this.route });
  }

  private syncTabWithUrl(url: string): void {
    const index = this.getTabIndexFromUrl(url);
    this.activeTabIndex = index >= 0 ? index : 0;
  }

  private getTabIndexFromUrl(url: string): number {
    const primarySegments = this.router.parseUrl(url).root.children.primary?.segments ?? [];
    const leafSegment = primarySegments.length > 0 ? primarySegments[primarySegments.length - 1].path : '';
    return this.tabSegments.indexOf(leafSegment);
  }
}
