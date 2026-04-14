import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FPCPreviousRunsComponent } from './previous-runs.component';

describe('PreviousRunsComponent', () => {
  let component: FPCPreviousRunsComponent;
  let fixture: ComponentFixture<FPCPreviousRunsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [FPCPreviousRunsComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(FPCPreviousRunsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
