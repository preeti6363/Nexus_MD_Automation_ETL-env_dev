import { Routes } from '@angular/router';

import { CreateDatasetPageComponent } from './pages/create-dataset-page.component';
import { DatasetHomePageComponent } from './pages/dataset-home-page.component';
import { UploadDatasetPageComponent } from './pages/upload-dataset-page.component';
import { RecentRunsPageComponent } from './pages/recent-runs-page.component';

export const DATASET_ROUTES: Routes = [
  { path: '', component: DatasetHomePageComponent },
  { path: 'create', component: CreateDatasetPageComponent },
  { path: 'upload', component: UploadDatasetPageComponent },
  { path: 'recent-runs', component: RecentRunsPageComponent }
];

