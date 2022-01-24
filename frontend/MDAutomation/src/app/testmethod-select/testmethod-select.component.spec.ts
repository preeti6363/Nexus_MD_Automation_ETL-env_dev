import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TestmethodSelectComponent } from './testmethod-select.component';

describe('TestmethodSelectComponent', () => {
  let component: TestmethodSelectComponent;
  let fixture: ComponentFixture<TestmethodSelectComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ TestmethodSelectComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(TestmethodSelectComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
