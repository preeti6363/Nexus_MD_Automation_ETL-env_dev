import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { SelectItem } from 'primeng/api';

import { UploadDatasetWorkflowFacade } from '../../../facade/upload-dataset-workflow.facade';
import { UploadDatasetComponent } from './upload-dataset.component';

describe('UploadDatasetComponent', () => {
  let fixture: ComponentFixture<UploadDatasetComponent>;
  let component: UploadDatasetComponent;

  let sitesSubject: BehaviorSubject<SelectItem[]>;
  let loadingSubject: BehaviorSubject<boolean>;
  let submitSuccessSubject: BehaviorSubject<boolean>;
  let errorMessageSubject: BehaviorSubject<string | null>;
  let facadeSpy: jasmine.SpyObj<UploadDatasetWorkflowFacade>;

  beforeEach(async () => {
    sitesSubject = new BehaviorSubject<SelectItem[]>([]);
    loadingSubject = new BehaviorSubject<boolean>(false);
    submitSuccessSubject = new BehaviorSubject<boolean>(false);
    errorMessageSubject = new BehaviorSubject<string | null>(null);

    facadeSpy = jasmine.createSpyObj<UploadDatasetWorkflowFacade>(
      'UploadDatasetWorkflowFacade',
      ['loadSites', 'submitUpload', 'resetState'],
      {
        sites$: sitesSubject.asObservable(),
        loading$: loadingSubject.asObservable(),
        submitSuccess$: submitSuccessSubject.asObservable(),
        errorMessage$: errorMessageSubject.asObservable()
      }
    );

    await TestBed.configureTestingModule({
      imports: [UploadDatasetComponent],
      schemas: [NO_ERRORS_SCHEMA]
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
    });
  });

  it('resets form and workflow state after successful upload', () => {
    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });
    component.uploadForm.controls.title.setValue('Dataset title');
    component.uploadForm.controls.site.setValue('B680');
    component.onFileSelected(file);

    submitSuccessSubject.next(true);

    expect(component.uploadForm.controls.title.value).toBe('');
    expect(component.uploadForm.controls.site.value).toBeNull();
    expect(component.uploadForm.controls.file.value).toBeNull();
    expect(component.fileValidationError).toBeNull();
    expect(facadeSpy.resetState).toHaveBeenCalled();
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

  it('clears currently selected file after upload error', () => {
    const file = new File(['csv'], 'dataset.csv', { type: 'text/csv' });
    component.onFileSelected(file);

    errorMessageSubject.next('Upload failed');

    expect(component.uploadErrorMessage).toBe('Upload failed');
    expect(component.uploadForm.controls.file.value).toBeNull();
    expect(component.selectedFileName).toBeNull();
  });
});




