import { RecentRunsFilterComponent } from './recent-runs-filter.component';

describe('RecentRunsFilterComponent', () => {
  it('emits typed value when title input changes', () => {
    const component = new RecentRunsFilterComponent();
    const emitSpy = spyOn(component.titleFilterChange, 'emit');

    component.onTitleFilterInput('Run 2026');

    expect(emitSpy).toHaveBeenCalledWith('Run 2026');
  });

  it('emits empty value when clear is clicked', () => {
    const component = new RecentRunsFilterComponent();
    const emitSpy = spyOn(component.titleFilterChange, 'emit');

    component.clearTitleFilter();

    expect(emitSpy).toHaveBeenCalledWith('');
  });

  it('emits date scope change when select button value changes', () => {
    const component = new RecentRunsFilterComponent();
    const emitSpy = spyOn(component.dateScopeChange, 'emit');

    component.onDateScopeChange('all');

    expect(emitSpy).toHaveBeenCalledWith('all');
  });

  it('emits refresh event when refresh button is clicked', () => {
    const component = new RecentRunsFilterComponent();
    const emitSpy = spyOn(component.refreshRequested, 'emit');

    component.onRefreshClick();

    expect(emitSpy).toHaveBeenCalled();
  });
});

