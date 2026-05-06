import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NoopAnimationsModule } from '@angular/platform-browser/animations';

import { UploadErrorDialogComponent } from './upload-error-dialog.component';

describe('UploadErrorDialogComponent', () => {
  let fixture: ComponentFixture<UploadErrorDialogComponent>;
  let component: UploadErrorDialogComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [NoopAnimationsModule, UploadErrorDialogComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(UploadErrorDialogComponent);
    component = fixture.componentInstance;
  });

  it('renders red warning header and message when visible', () => {
    component.visible = true;
    component.title = 'Upload error';
    component.message = 'Row 7: Product Variant is required.';

    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('.upload-error-icon')).not.toBeNull();
    expect(host.querySelector('.upload-error-title')?.textContent).toContain('Upload error');
    expect(host.querySelector('.upload-error-message')?.textContent).toContain('Row 7: Product Variant is required.');
  });

  it('emits visibleChange and closed when close is clicked', () => {
    component.visible = true;
    const visibleChangeSpy = spyOn(component.visibleChange, 'emit');
    const closedSpy = spyOn(component.closed, 'emit');

    component.close();

    expect(visibleChangeSpy).toHaveBeenCalledWith(false);
    expect(closedSpy).toHaveBeenCalled();
  });
});


