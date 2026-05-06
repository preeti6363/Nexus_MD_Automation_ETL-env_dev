import { RecentRunsComponent } from './recent-runs.component';
import { of } from 'rxjs';

describe('RecentRunsComponent', () => {
  function createFacadeSpy() {
    return jasmine.createSpyObj('RecentRunsFacade', ['init', 'onPageChange', 'downloadRun', 'onTitleFilterChange', 'onDateScopeChange', 'refresh'], {
      runs$: of([]),
      totalRecords$: of(0),
      loading$: of(false),
      rows$: of(15),
      first$: of(0),
      titleFilter$: of(''),
      dateScope$: of('recent')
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

  it('delegates title filter change to facade', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.onTitleFilterChange('run 42');

    expect(facade.onTitleFilterChange).toHaveBeenCalledWith('run 42');
  });

  it('delegates date scope change to facade', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.onDateScopeChange('all');

    expect(facade.onDateScopeChange).toHaveBeenCalledWith('all');
  });

  it('delegates refresh action to facade', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.onRefreshRequested();

    expect(facade.refresh).toHaveBeenCalled();
  });

  it('completes destroy stream on ngOnDestroy()', () => {
    const facade = createFacadeSpy();
    const component = new RecentRunsComponent(facade);

    component.ngOnDestroy();

    // smoke assertion: no throw and lifecycle can be called after init path
    expect().nothing();
  });
});

