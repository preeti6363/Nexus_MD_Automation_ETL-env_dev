import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HttpClientTestingModule } from '@angular/common/http/testing';
import { MatTooltipModule } from '@angular/material/tooltip';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';
import { ActivatedRoute } from '@angular/router';
import { RouterTestingModule } from '@angular/router/testing';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';

import { ColumnManagerTriggerComponent } from '../column-manager';
import { ToastService } from '../shared/toast/toast.service';
import { AuditTrailService } from '../services/audit-trail.service';
import { ProductService } from '../services/product.service';
import { LiveAnnouncer } from '@angular/cdk/a11y';

import { HomeComponent } from './home.component';

describe('HomeComponent', () => {
  let component: HomeComponent;
  let fixture: ComponentFixture<HomeComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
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
          useValue: {
            username: 'ExistingUser',
            token: 'ExistingToken',
            getsamlresponseapi: jasmine.createSpy('getsamlresponseapi'),
            logout: jasmine.createSpy('logout')
          }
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
            get: jasmine.createSpy('get').and.returnValue('TestUser')
          } as Partial<StorageService>
        },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              queryParamMap: {
                get: () => 'tool-shortname'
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
          useValue: toastService
        }
      ]
    })
    .compileComponents();

    fixture = TestBed.createComponent(HomeComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
