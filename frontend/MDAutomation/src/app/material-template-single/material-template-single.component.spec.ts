import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MaterialTemplateSingleComponent } from './material-template-single.component';

describe('FpcTemplateSingleComponent', () => {
  let component: MaterialTemplateSingleComponent;
  let fixture: ComponentFixture<MaterialTemplateSingleComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [MaterialTemplateSingleComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(MaterialTemplateSingleComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
