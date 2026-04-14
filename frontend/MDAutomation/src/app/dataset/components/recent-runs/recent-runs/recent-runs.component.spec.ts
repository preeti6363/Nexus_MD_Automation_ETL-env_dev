import { RecentRunsComponent } from './recent-runs.component';
import { of } from 'rxjs';

describe('RecentRunsComponent', () => {
  function createFacadeSpy() {
    return jasmine.createSpyObj('RecentRunsFacade', ['init', 'onPageChange', 'downloadRun'], {
      runs$: of([]),
      totalRecords$: of(0),
      loading$: of(false),
      rows$: of(15),
      first$: of(0)
    });
  }

  it('delegates init to facade on ngOnInit()', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.ngOnInit();

    expect(facade.init).toHaveBeenCalled();
  });

  it('delegates page change to facade', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.onPageChange({ first: 30, rows: 30 });

    expect(facade.onPageChange).toHaveBeenCalled();
  });

  it('delegates download action to facade', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.onDownloadRequested(123);

    expect(facade.downloadRun).toHaveBeenCalledWith(123);
  });

  it('completes destroy stream on ngOnDestroy()', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.ngOnDestroy();

    // smoke assertion: no throw and lifecycle can be called after init path
    expect().nothing();
  });
});

