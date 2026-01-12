import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DatasetTabsComponent } from './dataset-tabs.component';

describe('FpcTemplateSingleComponent', () => {
  let component: DatasetTabsComponent;
  let fixture: ComponentFixture<DatasetTabsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DatasetTabsComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(DatasetTabsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
