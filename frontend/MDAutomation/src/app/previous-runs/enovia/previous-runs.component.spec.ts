import { ComponentFixture, TestBed } from '@angular/core/testing';

import { EnoviaPreviousRunsComponent } from './previous-runs.component';

describe('PreviousRunsComponent', () => {
  let component: EnoviaPreviousRunsComponent;
  let fixture: ComponentFixture<EnoviaPreviousRunsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [EnoviaPreviousRunsComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(EnoviaPreviousRunsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
