import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { of } from 'rxjs';

import { ProductService } from '../services/product.service';
import { AuditTrailService } from '../services/audit-trail.service';

import { DataLoadComponent } from './data-load.component';

describe('DataLoadComponent', () => {
  let component: DataLoadComponent;
  let fixture: ComponentFixture<DataLoadComponent>;
  let productServiceMock: any;
  let auditTrailServiceMock: any;

  beforeEach(async () => {
    productServiceMock = jasmine.createSpyObj<ProductService>('ProductService', [
      'logout',
      'getMAFrame',
      'postTMSelected',
      'postSamplingPlanShortcutLoad',
    ]);
    productServiceMock.token = 'token';
    productServiceMock.username = 'user';
    productServiceMock.getMAFrame.and.returnValue([]);
    productServiceMock.postTMSelected.and.returnValue(of({}));
    productServiceMock.postSamplingPlanShortcutLoad.and.returnValue(of({ loaded: false }));
    auditTrailServiceMock = jasmine.createSpyObj<AuditTrailService>('AuditTrailService', [
      'storeOnLocalStorage',
      'getFromLocalStorage',
      'clearStorageKey',
    ]);
    auditTrailServiceMock.getFromLocalStorage.and.callFake((key: string) =>
      key === 'user-sampling-plan-shortcut' ? JSON.stringify({ sampling_plan_id: 'PLAN1' }) : [],
    );

    await TestBed.configureTestingModule({
      declarations: [ DataLoadComponent ],
      providers: [
        { provide: ProductService, useValue: productServiceMock },
        { provide: AuditTrailService, useValue: auditTrailServiceMock },
        { provide: Router, useValue: { navigate: jasmine.createSpy('navigate') } },
      ],
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(DataLoadComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should prepare shortcut data without calling the normal transform endpoint', () => {
    component.beginTransformLoad();

    expect(productServiceMock.postSamplingPlanShortcutLoad).toHaveBeenCalledWith({
      username: 'user',
      sampling_plan_id: 'PLAN1',
      load_approval: false,
    });
    expect(productServiceMock.postTMSelected).not.toHaveBeenCalled();
    expect(component.isLoaded).toBeTrue();
    expect(component.loadSuccessfull).toBeFalse();
  });

  it('should load the existing plan only after explicit approval', () => {
    component.loadApproval = true;
    productServiceMock.postSamplingPlanShortcutLoad.and.returnValue(of({ loaded: true }));

    component.beginTransformLoad();

    expect(productServiceMock.postSamplingPlanShortcutLoad).toHaveBeenCalledWith({
      username: 'user',
      sampling_plan_id: 'PLAN1',
      load_approval: true,
    });
    expect(component.loadSuccessfull).toBeTrue();
    expect(auditTrailServiceMock.clearStorageKey).toHaveBeenCalledWith('user-sampling-plan-shortcut');
  });

  it('should leave the normal manual transformation endpoint unchanged', () => {
    auditTrailServiceMock.getFromLocalStorage.and.returnValue(null);

    component.beginTransformLoad();

    expect(productServiceMock.postTMSelected).toHaveBeenCalled();
    expect(productServiceMock.postSamplingPlanShortcutLoad).not.toHaveBeenCalled();
  });

  it('should clear the shortcut marker when returning from the load page', () => {
    component.returnWelcome();

    expect(auditTrailServiceMock.clearStorageKey).toHaveBeenCalledWith('user-sampling-plan-shortcut');
  });
});
