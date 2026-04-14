import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MaterialPreviousRunsComponent } from './previous-runs.component';

describe('PreviousRunsComponent', () => {
  let component: MaterialPreviousRunsComponent;
  let fixture: ComponentFixture<MaterialPreviousRunsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [MaterialPreviousRunsComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(MaterialPreviousRunsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
