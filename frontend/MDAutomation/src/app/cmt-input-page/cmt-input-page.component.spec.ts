import { ComponentFixture, TestBed } from '@angular/core/testing';

import { CmtInputPageComponent } from './cmt-input-page.component';

describe('CmtInputPageComponent', () => {
  let component: CmtInputPageComponent;
  let fixture: ComponentFixture<CmtInputPageComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ CmtInputPageComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(CmtInputPageComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
