import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MasterMethodMatchComponent } from './master-method-match.component';

describe('MasterMethodMatchComponent', () => {
  let component: MasterMethodMatchComponent;
  let fixture: ComponentFixture<MasterMethodMatchComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ MasterMethodMatchComponent ]
    })
    .compileComponents();
  });

  beforeEach(() => {
    fixture = TestBed.createComponent(MasterMethodMatchComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
