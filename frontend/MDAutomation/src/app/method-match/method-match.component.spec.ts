import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MethodMatchComponent } from './method-match.component';

describe('MethodMatchComponent', () => {
  let component: MethodMatchComponent;
  let fixture: ComponentFixture<MethodMatchComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ MethodMatchComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(MethodMatchComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
