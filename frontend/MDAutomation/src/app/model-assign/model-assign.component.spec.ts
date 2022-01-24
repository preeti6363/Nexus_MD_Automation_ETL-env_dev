import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ModelAssignComponent } from './model-assign.component';

describe('ModelAssignComponent', () => {
  let component: ModelAssignComponent;
  let fixture: ComponentFixture<ModelAssignComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ ModelAssignComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(ModelAssignComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
