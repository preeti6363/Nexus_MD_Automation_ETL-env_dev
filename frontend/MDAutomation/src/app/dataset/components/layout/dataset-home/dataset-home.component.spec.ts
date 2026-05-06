import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { DatasetHomeComponent } from './dataset-home.component';

describe('DatasetHomeComponent', () => {
  let fixture: ComponentFixture<DatasetHomeComponent>;
  let component: DatasetHomeComponent;
  let routerSpy: jasmine.SpyObj<Router>;

  beforeEach(async () => {
    routerSpy = jasmine.createSpyObj<Router>('Router', ['navigateByUrl']);

    await TestBed.configureTestingModule({
      imports: [DatasetHomeComponent],
      providers: [{ provide: Router, useValue: routerSpy }]
    }).compileComponents();

    fixture = TestBed.createComponent(DatasetHomeComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('renders three navigation buttons', () => {
    const actionButtons = fixture.nativeElement.querySelectorAll('.dataset-home-action');
    expect(actionButtons.length).toBe(3);
  });

  it('renders icon-pair image with Copy Material label', () => {
    const brandImage: HTMLImageElement | null = fixture.nativeElement.querySelector('.dataset-home-icon');
    const brandLabel: HTMLElement | null = fixture.nativeElement.querySelector('.dataset-home-brand-label');

    expect(brandImage).not.toBeNull();
    expect(brandLabel?.textContent?.trim()).toBe('Copy Material');
  });

  it('navigates to selected dataset page', () => {
    component.navigateTo('/home/dataset/upload');

    expect(routerSpy.navigateByUrl).toHaveBeenCalledWith('/home/dataset/upload');
  });
});

