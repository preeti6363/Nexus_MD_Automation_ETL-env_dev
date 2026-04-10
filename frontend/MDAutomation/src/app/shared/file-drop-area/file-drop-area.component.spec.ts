import { ComponentFixture, fakeAsync, TestBed, tick } from '@angular/core/testing';

import { FileDropAreaComponent } from './file-drop-area.component';

describe('FileDropAreaComponent', () => {
  let component: FileDropAreaComponent;
  let fixture: ComponentFixture<FileDropAreaComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FileDropAreaComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(FileDropAreaComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('emits fileSelected for valid file', () => {
    const validFile = new File(['a,b'], 'dataset.csv', { type: 'text/csv' });
    const fileSelectedSpy = spyOn(component.fileSelected, 'emit');
    const validationErrorSpy = spyOn(component.validationError, 'emit');

    component.onFileSelect(createFileSelectEvent(validFile));

    expect(fileSelectedSpy).toHaveBeenCalledWith(validFile);
    expect(validationErrorSpy).toHaveBeenCalledWith(null);
    expect(component.errorMessage).toBeNull();
  });

  it('emits validation error for unsupported extension', () => {
    const invalidFile = new File(['a,b'], 'dataset.txt', { type: 'text/plain' });
    const fileSelectedSpy = spyOn(component.fileSelected, 'emit');
    const validationErrorSpy = spyOn(component.validationError, 'emit');

    component.onFileSelect(createFileSelectEvent(invalidFile));

    expect(fileSelectedSpy).not.toHaveBeenCalled();
    expect(validationErrorSpy).toHaveBeenCalledWith('Unsupported file format. Allowed formats: .xlsx, .xls, .csv');
    expect(component.errorMessage).toBe('Unsupported file format. Allowed formats: .xlsx, .xls, .csv');
  });

  it('emits validation error for file exceeding max size', () => {
    component.maxFileSizeBytes = 5;
    const largeFile = new File(['123456789'], 'dataset.csv', { type: 'text/csv' });
    const fileSelectedSpy = spyOn(component.fileSelected, 'emit');
    const validationErrorSpy = spyOn(component.validationError, 'emit');

    component.onFileSelect(createFileSelectEvent(largeFile));

    expect(fileSelectedSpy).not.toHaveBeenCalled();
    expect(validationErrorSpy).toHaveBeenCalledWith('File is too large. Maximum allowed size is 0.1MB.');
  });

  it('ignores file select when component is disabled', () => {
    component.disabled = true;
    const validFile = new File(['a,b'], 'dataset.csv', { type: 'text/csv' });
    const fileSelectedSpy = spyOn(component.fileSelected, 'emit');
    const validationErrorSpy = spyOn(component.validationError, 'emit');

    component.onFileSelect(createFileSelectEvent(validFile));

    expect(fileSelectedSpy).not.toHaveBeenCalled();
    expect(validationErrorSpy).not.toHaveBeenCalled();
  });

  it('ignores dropped files when disabled', () => {
    component.disabled = true;
    const fileSelectedSpy = spyOn(component.fileSelected, 'emit');
    const dragEvent = createDropEvent(new File(['a,b'], 'dataset.csv', { type: 'text/csv' }));

    component.onDrop(dragEvent);

    expect(fileSelectedSpy).not.toHaveBeenCalled();
    expect(component.isDragOver).toBe(false);
  });

  it('toggles drag-over state on drag events', () => {
    const dragEvent = createDropEvent();

    component.onDragOver(dragEvent);
    expect(component.isDragOver).toBe(true);

    component.onDragLeave(dragEvent);
    expect(component.isDragOver).toBe(false);
  });

  it('opens file picker on Enter key when enabled', () => {
    const clickSpy = jasmine.createSpy('click');
    const fileInput = { click: clickSpy } as unknown as HTMLInputElement;
    const keyboardEvent = new KeyboardEvent('keydown', { key: 'Enter' });

    component.onDropAreaKeydown(keyboardEvent, fileInput);

    expect(clickSpy).toHaveBeenCalled();
  });

  it('stores selected file name after successful file selection', () => {
    const validFile = new File(['a,b'], 'dataset.csv', { type: 'text/csv' });

    component.onFileSelect(createFileSelectEvent(validFile));

    expect(component.displayedFileName).toBe('dataset.csv');
  });

  it('prefers external selectedFileName input over internal state', () => {
    const validFile = new File(['a,b'], 'local.csv', { type: 'text/csv' });
    component.onFileSelect(createFileSelectEvent(validFile));
    component.selectedFileName = 'external.csv';

    expect(component.displayedFileName).toBe('external.csv');
  });

  it('clears previously selected file when next selection is invalid', () => {
    const validFile = new File(['a,b'], 'dataset.csv', { type: 'text/csv' });
    const invalidFile = new File(['a,b'], 'dataset.txt', { type: 'text/plain' });

    component.onFileSelect(createFileSelectEvent(validFile));
    expect(component.displayedFileName).toBe('dataset.csv');

    component.onFileSelect(createFileSelectEvent(invalidFile));
    expect(component.displayedFileName).toBeNull();
  });

  it('triggers success animation when file is selected', fakeAsync(() => {
    const validFile = new File(['a,b'], 'dataset.csv', { type: 'text/csv' });

    component.onFileSelect(createFileSelectEvent(validFile));
    tick(0);

    expect(component.fileInfoAnimate).toBeTrue();

    component.onFileInfoAnimationEnd();
    expect(component.fileInfoAnimate).toBeFalse();

    component.onFileSelect(createFileSelectEvent(validFile));
    tick(0);
    expect(component.fileInfoAnimate).toBeTrue();
  }));

  it('triggers error animation for invalid files', fakeAsync(() => {
    const invalidFile = new File(['a,b'], 'dataset.txt', { type: 'text/plain' });

    component.onFileSelect(createFileSelectEvent(invalidFile));
    tick(0);

    expect(component.errorAnimate).toBeTrue();

    component.onErrorAnimationEnd();
    expect(component.errorAnimate).toBeFalse();

    component.onFileSelect(createFileSelectEvent(invalidFile));
    tick(0);
    expect(component.errorAnimate).toBeTrue();
  }));

  it('triggers error animation for external upload error message', fakeAsync(() => {
    component.externalErrorMessage = 'Upload failed';
    tick(0);

    expect(component.displayedErrorMessage).toBe('Upload failed');
    expect(component.errorAnimate).toBeTrue();
  }));
});

function createFileSelectEvent(file: File): Event {
  const input = document.createElement('input');
  const dataTransfer = new DataTransfer();
  dataTransfer.items.add(file);

  Object.defineProperty(input, 'files', {
    value: dataTransfer.files,
    writable: false
  });

  return { target: input } as unknown as Event;
}

function createDropEvent(file?: File): DragEvent {
  const dataTransfer = new DataTransfer();
  if (file) {
    dataTransfer.items.add(file);
  }

  return {
    preventDefault: () => undefined,
    stopPropagation: () => undefined,
    dataTransfer
  } as unknown as DragEvent;
}




