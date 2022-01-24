import { ComponentFixture, TestBed } from '@angular/core/testing';

import { CmtOutputPageComponent } from './cmt-output-page.component';

describe('CmtOutputPageComponent', () => {
  let component: CmtOutputPageComponent;
  let fixture: ComponentFixture<CmtOutputPageComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ CmtOutputPageComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(CmtOutputPageComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
