import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PreviousRunsComponent } from './previous-runs.component';

describe('PreviousRunsComponent', () => {
  let component: PreviousRunsComponent;
  let fixture: ComponentFixture<PreviousRunsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PreviousRunsComponent]
    })
    .compileComponents();
    
    fixture = TestBed.createComponent(PreviousRunsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
