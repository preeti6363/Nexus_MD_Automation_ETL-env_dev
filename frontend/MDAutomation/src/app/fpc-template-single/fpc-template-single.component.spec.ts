import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FpcTemplateSingleComponent } from './fpc-template-single.component';

describe('FpcTemplateSingleComponent', () => {
  let component: FpcTemplateSingleComponent;
  let fixture: ComponentFixture<FpcTemplateSingleComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FpcTemplateSingleComponent]
    })
    .compileComponents();
    
    fixture = TestBed.createComponent(FpcTemplateSingleComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
