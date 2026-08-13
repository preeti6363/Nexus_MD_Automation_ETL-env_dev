import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HttpClientTestingModule } from '@angular/common/http/testing';
import { MatTooltipModule } from '@angular/material/tooltip';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { ActivatedRoute } from '@angular/router';
import { RouterTestingModule } from '@angular/router/testing';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { LiveAnnouncer } from '@angular/cdk/a11y';
import { of, throwError } from 'rxjs';

import { ColumnManagerApiService, ColumnManagerTriggerComponent } from '../column-manager';
import { ToastService } from '../shared/toast/toast.service';
import { AuditTrailService } from '../services/audit-trail.service';
import { ProductService } from '../services/product.service';
import { environment } from '../../environments/environment';

import { HomeComponent } from './home.component';

interface ProductServiceStubOverrides {
  readonly username?: string;
  readonly token?: string;
  readonly getsamlresponseapi?: jasmine.Spy;
  readonly logout?: jasmine.Spy;
}

interface HomeComponentTestSetup {
  readonly storageValues?: Readonly<Record<string, string | null>>;
  readonly shortname?: string | null;
  readonly productServiceOverrides?: ProductServiceStubOverrides;
  readonly columnManagerApiServiceOverride?: jasmine.SpyObj<ColumnManagerApiService>;
}

describe('HomeComponent', () => {
  let component: HomeComponent;
  let fixture: ComponentFixture<HomeComponent>;
  let columnManagerApiService: jasmine.SpyObj<ColumnManagerApiService>;

  const originalSkipSSO = environment.skipSSO;

  afterEach(() => {
    environment.skipSSO = originalSkipSSO;
  });

  function createComponent(setup: HomeComponentTestSetup = {}): void {
    const storageValues: Readonly<Record<string, string | null>> = {
      userid: 'TestUser',
      samltoken: null,
      ...setup.storageValues
    };

    const productServiceStub = {
      username: 'ExistingUser',
      token: 'ExistingToken',
      getsamlresponseapi: jasmine.createSpy('getsamlresponseapi'),
      logout: jasmine.createSpy('logout'),
      ...setup.productServiceOverrides
    };

    columnManagerApiService = setup.columnManagerApiServiceOverride
      ?? jasmine.createSpyObj<ColumnManagerApiService>('ColumnManagerApiService', ['prefetchAllColumnConfigs']);

    if (!setup.columnManagerApiServiceOverride) {
      columnManagerApiService.prefetchAllColumnConfigs.and.returnValue(of(undefined));
    }

    TestBed.configureTestingModule({
      declarations: [HomeComponent],
      imports: [
        HttpClientTestingModule,
        NoopAnimationsModule,
        MatTooltipModule,
        RouterTestingModule,
        ColumnManagerTriggerComponent
      ],
      providers: [
        {
          provide: ProductService,
          useValue: productServiceStub
        },
        {
          provide: AuditTrailService,
          useValue: {
            storeOnLocalStorage: jasmine.createSpy('storeOnLocalStorage')
          }
        },
        {
          provide: SESSION_STORAGE,
          useValue: {
            get: jasmine.createSpy('get').and.callFake((key: string) => storageValues[key] ?? null)
          } as Partial<StorageService>
        },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              queryParamMap: {
                get: () => (setup.shortname === undefined ? 'tool-shortname' : setup.shortname)
              }
            }
          }
        },
        {
          provide: LiveAnnouncer,
          useValue: jasmine.createSpyObj<LiveAnnouncer>('LiveAnnouncer', ['announce'])
        },
        {
          provide: ToastService,
          useValue: jasmine.createSpyObj<ToastService>('ToastService', ['showSuccess', 'showError'])
        },
        {
          provide: ColumnManagerApiService,
          useValue: columnManagerApiService
        }
      ]
    })
    .compileComponents();

    fixture = TestBed.createComponent(HomeComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  }

  it('should create', () => {
    createComponent();
    expect(component).toBeTruthy();
  });

  it('prefetches Column Manager settings once the skipSSO path establishes the test user', () => {
    environment.skipSSO = true;
    createComponent({
      productServiceOverrides: { username: '', token: '' }
    });

    expect(columnManagerApiService.prefetchAllColumnConfigs).toHaveBeenCalledTimes(1);
  });

  it('prefetches Column Manager settings for a robot user established via samltoken', () => {
    createComponent({
      storageValues: { samltoken: 'saml_response' },
      shortname: null
    });

    expect(columnManagerApiService.prefetchAllColumnConfigs).toHaveBeenCalledTimes(1);
  });

  it('prefetches Column Manager settings after a successful SAML response callback', () => {
    const getsamlresponseapi = jasmine.createSpy('getsamlresponseapi')
      .and.returnValue(of({ saml_response: 'saml-token-value' }));

    createComponent({
      shortname: null,
      productServiceOverrides: { username: '', token: '', getsamlresponseapi }
    });

    expect(getsamlresponseapi).toHaveBeenCalled();
    expect(columnManagerApiService.prefetchAllColumnConfigs).toHaveBeenCalledTimes(1);
  });

  it('prefetches Column Manager settings when username/token are already set on init', () => {
    createComponent();

    expect(columnManagerApiService.prefetchAllColumnConfigs).toHaveBeenCalledTimes(1);
  });

  it('does not prefetch when an existing username has no active token', () => {
    createComponent({
      productServiceOverrides: { username: 'ExistingUser', token: '' }
    });

    expect(columnManagerApiService.prefetchAllColumnConfigs).not.toHaveBeenCalled();
  });

  it('logs a prefetch failure without throwing or blocking component initialization', () => {
    const failingColumnManagerApiService = jasmine.createSpyObj<ColumnManagerApiService>(
      'ColumnManagerApiService',
      ['prefetchAllColumnConfigs']
    );
    failingColumnManagerApiService.prefetchAllColumnConfigs.and.returnValue(
      throwError(() => new Error('Column Manager prefetch failed'))
    );
    const consoleErrorSpy = spyOn(console, 'error');

    expect(() => createComponent({
      columnManagerApiServiceOverride: failingColumnManagerApiService
    })).not.toThrow();

    expect(consoleErrorSpy).toHaveBeenCalled();
    expect(component).toBeTruthy();
  });
});
