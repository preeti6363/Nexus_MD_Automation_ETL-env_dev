import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MasterSmeReviewComponent } from './master-sme-review.component';

describe('MasterSmeReviewComponent', () => {
  let component: MasterSmeReviewComponent;
  let fixture: ComponentFixture<MasterSmeReviewComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ MasterSmeReviewComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(MasterSmeReviewComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
