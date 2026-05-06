import { CreateDatasetPageComponent } from './create-dataset-page.component';
import { DatasetHomePageComponent } from './dataset-home-page.component';
import { RecentRunsPageComponent } from './recent-runs-page.component';
import { UploadDatasetPageComponent } from './upload-dataset-page.component';
import { DATASET_ROUTES } from '../dataset.routes';

describe('DATASET_ROUTES', () => {
  it('maps feature root to dataset home page', () => {
    expect(DATASET_ROUTES[0]).toEqual({
      path: '',
      component: DatasetHomePageComponent
    });
  });

  it('maps feature child routes', () => {
    expect(DATASET_ROUTES).toContain(jasmine.objectContaining({ path: 'create' }));
    expect(DATASET_ROUTES).toContain(jasmine.objectContaining({ path: 'upload' }));
    expect(DATASET_ROUTES).toContain(jasmine.objectContaining({ path: 'recent-runs' }));
  });

  it('maps route paths to route-level pages', () => {
    const createRoute = DATASET_ROUTES.find((route) => route.path === 'create');
    const uploadRoute = DATASET_ROUTES.find((route) => route.path === 'upload');
    const recentRunsRoute = DATASET_ROUTES.find((route) => route.path === 'recent-runs');

    expect(createRoute?.component).toBe(CreateDatasetPageComponent);
    expect(uploadRoute?.component).toBe(UploadDatasetPageComponent);
    expect(recentRunsRoute?.component).toBe(RecentRunsPageComponent);
  });
});

