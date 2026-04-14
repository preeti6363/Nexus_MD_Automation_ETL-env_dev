import { Component } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, Event as RouterEvent, NavigationEnd, Router } from '@angular/router';
import { TabViewModule } from 'primeng/tabview';
import { Subject } from 'rxjs';

import { DatasetTabsComponent } from './dataset-tabs.component';

@Component({
  selector: 'app-create-dataset',
  standalone: true,
  template: '<div class="create-dataset-stub"></div>'
})
class CreateDatasetStubComponent {}

@Component({
  selector: 'app-upload-dataset',
  standalone: true,
  template: '<div class="upload-dataset-stub"></div>'
})
class UploadDatasetStubComponent {}

@Component({
  selector: 'app-dataset-container',
  standalone: true,
  template: '<ng-content></ng-content>'
})
class DatasetContainerStubComponent {}

describe('DatasetTabsComponent', () => {
  let component: DatasetTabsComponent;
  let fixture: ComponentFixture<DatasetTabsComponent>;
  let router: jasmine.SpyObj<Router>;
  let activatedRoute: ActivatedRoute;
  let routerEvents$: Subject<RouterEvent>;

  beforeEach(async () => {
    routerEvents$ = new Subject<RouterEvent>();
    activatedRoute = {} as ActivatedRoute;
    router = jasmine.createSpyObj<Router>('Router', ['navigate', 'parseUrl'], {
      url: '/home/dataset/create',
      events: routerEvents$.asObservable()
    });

    router.parseUrl.and.callFake((url: string) => {
      const cleanPath = url.split('?')[0].split('#')[0];
      const segments = cleanPath.split('/').filter(Boolean).map((path) => ({ path }));
      return { root: { children: { primary: { segments } } } } as any;
    });

    await TestBed.configureTestingModule({
      imports: [DatasetTabsComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ActivatedRoute, useValue: activatedRoute }
      ]
    })
      .overrideComponent(DatasetTabsComponent, {
        set: {
          imports: [
            TabViewModule,
            DatasetContainerStubComponent,
            CreateDatasetStubComponent,
            UploadDatasetStubComponent
          ]
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(DatasetTabsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  afterEach(() => {
    component.ngOnDestroy();
    routerEvents$.complete();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('sets create tab as active for create url on init', () => {
    expect(component.activeTabIndex).toBe(0);
  });

  it('renders upload component in real template scope', () => {
    const uploadHost = fixture.nativeElement.querySelector('app-upload-dataset');
    expect(uploadHost).not.toBeNull();
  });

  it('synchronizes active tab with router navigation events', () => {
    routerEvents$.next(new NavigationEnd(1, '/home/dataset/upload', '/home/dataset/upload'));

    expect(component.activeTabIndex).toBe(1);
  });

  it('navigates relatively to upload when upload tab is selected', () => {
    component.onTabChange(1);

    expect(router.navigate).toHaveBeenCalledWith(['../', 'upload'], { relativeTo: activatedRoute });
  });

  it('does not navigate when selected tab matches current segment', () => {
    component.onTabChange(0);

    expect(router.navigate).not.toHaveBeenCalled();
  });
});
