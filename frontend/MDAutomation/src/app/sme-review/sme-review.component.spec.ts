import { ComponentFixture, TestBed } from '@angular/core/testing';

import { SmeReviewComponent } from './sme-review.component';

describe('SmeReviewComponent', () => {
  let component: SmeReviewComponent;
  let fixture: ComponentFixture<SmeReviewComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ SmeReviewComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(SmeReviewComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
