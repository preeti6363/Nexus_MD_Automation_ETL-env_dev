import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { SelectItem } from 'primeng/api';
import { Router } from '@angular/router';

import { UploadDatasetWorkflowFacade } from '../../../facade/upload-dataset-workflow.facade';
import { UploadDatasetResponseDto } from '../../../models/dataset.dto';
import { UploadDatasetComponent } from './upload-dataset.component';

describe('UploadDatasetComponent', () => {
  let fixture: ComponentFixture<UploadDatasetComponent>;
  let component: UploadDatasetComponent;

  let sitesSubject: BehaviorSubject<SelectItem[]>;
  let sitesLoadingSubject: BehaviorSubject<boolean>;
  let loadingSubject: BehaviorSubject<boolean>;
  let submitSuccessSubject: BehaviorSubject<boolean>;
  let submitSuccessDataSubject: BehaviorSubject<UploadDatasetResponseDto | null>;
  let unmappedErrorMessageSubject: BehaviorSubject<string | null>;
  let facadeSpy: jasmine.SpyObj<UploadDatasetWorkflowFacade>;
  let routerSpy: jasmine.SpyObj<Router>;

  beforeEach(async () => {
    sitesSubject = new BehaviorSubject<SelectItem[]>([]);
    sitesLoadingSubject = new BehaviorSubject<boolean>(false);
    loadingSubject = new BehaviorSubject<boolean>(false);
    submitSuccessSubject = new BehaviorSubject<boolean>(false);
    submitSuccessDataSubject = new BehaviorSubject<UploadDatasetResponseDto | null>(null);
    unmappedErrorMessageSubject = new BehaviorSubject<string | null>(null);
    routerSpy = jasmine.createSpyObj<Router>('Router', ['navigate']);

    facadeSpy = jasmine.createSpyObj<UploadDatasetWorkflowFacade>(
      'UploadDatasetWorkflowFacade',
      ['loadSites', 'submitUpload', 'resetState'],
      {
        sites$: sitesSubject.asObservable(),
        sitesLoading$: sitesLoadingSubject.asObservable(),
        loading$: loadingSubject.asObservable(),
        submitSuccess$: submitSuccessSubject.asObservable(),
        submitSuccessData$: submitSuccessDataSubject.asObservable(),
        unmappedErrorMessage$: unmappedErrorMessageSubject.asObservable()
      }
    );

    await TestBed.configureTestingModule({
      imports: [UploadDatasetComponent],
      schemas: [NO_ERRORS_SCHEMA],
      providers: [{ provide: Router, useValue: routerSpy }]
    })
      .overrideComponent(UploadDatasetComponent, {
        set: {
          imports: [],
          providers: [{ provide: UploadDatasetWorkflowFacade, useValue: facadeSpy }],
          template: '<div>upload-dataset-test</div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(UploadDatasetComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('initializes form and loads sites on init', () => {
    expect(component.uploadForm).toBeTruthy();
    expect(facadeSpy.loadSites).toHaveBeenCalled();
  });

  it('updates sites from workflow stream', () => {
    sitesSubject.next([{ label: 'B680', value: 'B680' }]);

    expect(component.sites).toEqual([{ label: 'B680', value: 'B680' }]);
  });

  it('does not submit when form is invalid', () => {
    component.submitUpload();

    expect(facadeSpy.submitUpload).not.toHaveBeenCalled();
  });

  it('submits valid upload model to facade', () => {
    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });

    component.uploadForm.controls.title.setValue('Dataset title');
    component.uploadForm.controls.site.setValue('B680');
    component.onFileSelected(file);

    component.submitUpload();

    expect(facadeSpy.submitUpload).toHaveBeenCalledWith({
      title: 'Dataset title',
      site: 'B680',
      file
    }, component.uploadForm);
  });

  it('downloads batches and samples template file', () => {
    const anchor = document.createElement('a');
    const clickSpy = spyOn(anchor, 'click');
    spyOn(document, 'createElement').and.returnValue(anchor);

    component.downloadTemplate();

    expect(document.createElement).toHaveBeenCalledWith('a');
    expect(anchor.download).toBe('MD Automation Create Batches & Samples Template.xlsx');
    expect(anchor.getAttribute('href')).toBe('assets/templates/MD%20Automation%20Create%20Batches%20%26%20Samples%20Template.xlsx');
    expect(clickSpy).toHaveBeenCalled();
  });

  it('navigates to dataset home when Cancel is clicked', () => {
    component.onCancel();

    expect(routerSpy.navigate).toHaveBeenCalledWith(['/home/dataset']);
  });

  it('opens success modal with details and resets form after successful upload', () => {
    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });
    component.uploadForm.controls.title.setValue('Dataset title');
    component.uploadForm.controls.site.setValue('B680');
    component.onFileSelected(file);

    submitSuccessDataSubject.next({
      dataset_run_id: 164,
      status: 'InProgress',
      details: 'Queued 4 batches for processing'
    });

    expect(component.successModalVisible).toBe(true);
    expect(component.successDetailsMessage).toBe('Queued 4 batches for processing');
    expect(component.uploadForm.controls.title.value).toBe('');
    expect(component.uploadForm.controls.site.value).toBeNull();
    expect(component.uploadForm.controls.file.value).toBeNull();
    expect(component.fileValidationError).toBeNull();
    expect(facadeSpy.resetState).toHaveBeenCalled();
  });

  it('closes success modal on Ok action', () => {
    component.successModalVisible = true;

    component.closeSuccessModal();

    expect(component.successModalVisible).toBe(false);
  });

  it('navigates to recent runs when Show in Recent Runs is clicked', () => {
    component.successModalVisible = true;

    component.showInRecentRuns();

    expect(component.successModalVisible).toBe(false);
    expect(routerSpy.navigate).toHaveBeenCalledWith(['/home/dataset/recent-runs']);
  });

  it('stores file validation error and invalidates file control', () => {
    component.onFileValidationError('Unsupported file format.');

    expect(component.fileValidationError).toBe('Unsupported file format.');
    expect(component.uploadForm.controls.file.value).toBeNull();
    expect(component.uploadForm.controls.file.errors).toEqual({ invalidFile: true });
  });

  it('exposes selected file name based on form control value', () => {
    expect(component.selectedFileName).toBeNull();

    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });
    component.onFileSelected(file);

    expect(component.selectedFileName).toBe('dataset.csv');
  });

  it('opens backend error modal for unmapped backend message', () => {
    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });
    component.onFileSelected(file);

    unmappedErrorMessageSubject.next('Row 7: Product Variant is required.');

    expect(component.backendErrorModalVisible).toBe(true);
    expect(component.backendErrorModalMessage).toBe('Row 7: Product Variant is required.');
    expect(component.uploadForm.controls.file.value).toEqual(file);
  });

  it('closes backend error modal on Ok action', () => {
    component.backendErrorModalVisible = true;

    component.closeBackendErrorModal();

    expect(component.backendErrorModalVisible).toBe(false);
  });
});




