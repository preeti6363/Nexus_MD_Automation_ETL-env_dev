import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FpcComponent } from './fpc.component';

describe('FpcComponent', () => {
  let component: FpcComponent;
  let fixture: ComponentFixture<FpcComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FpcComponent]
    })
    .compileComponents();
    
    fixture = TestBed.createComponent(FpcComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
