import { Component } from '@angular/core';

import { DatasetTabsComponent } from '../components/layout/dataset-tabs/dataset-tabs.component';

@Component({
  selector: 'app-upload-dataset-page',
  standalone: true,
  imports: [DatasetTabsComponent],
  template: '<app-dataset-tabs></app-dataset-tabs>'
})
export class UploadDatasetPageComponent {}
