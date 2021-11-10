import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AuditDataLoadComponent } from './audit-data-load.component';

describe('AuditDataLoadComponent', () => {
  let component: AuditDataLoadComponent;
  let fixture: ComponentFixture<AuditDataLoadComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ AuditDataLoadComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(AuditDataLoadComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
