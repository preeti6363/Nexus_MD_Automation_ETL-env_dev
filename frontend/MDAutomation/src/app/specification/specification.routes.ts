import { CanDeactivateFn, Routes } from '@angular/router';

import { SpecificationHomePageComponent } from './pages/specification-home-page.component';
import { SpecificationDetailPageComponent } from './pages/specification-detail-page.component';
import { SpecificationSearchPageComponent } from './pages/specification-search-page.component';

export const specificationWriteGuard: CanDeactivateFn<SpecificationDetailPageComponent> =
  (component) => component.canLeave();

export const SPECIFICATION_ROUTES: Routes = [
  { path: '', component: SpecificationHomePageComponent },
  { path: 'search', component: SpecificationSearchPageComponent },
  {
    path: 'details/:specificationId/:specificationVersion',
    component: SpecificationDetailPageComponent,
    canDeactivate: [specificationWriteGuard]
  }
];
