import { ComponentFixture, TestBed } from '@angular/core/testing';

import { SpecificationHomeComponent } from './specification-home.component';

describe('SpecificationHomeComponent', () => {
  let fixture: ComponentFixture<SpecificationHomeComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SpecificationHomeComponent]
    }).compileComponents();

    fixture = TestBed.createComponent(SpecificationHomeComponent);
    fixture.detectChanges();
  });

  it('renders the heading and introductory pending-scope content', () => {
    const heading: HTMLHeadingElement | null = fixture.nativeElement.querySelector('h2');
    const introduction: HTMLParagraphElement | null = fixture.nativeElement.querySelector(
      '#specification-home-description'
    );

    expect(heading?.textContent?.trim()).toBe('Specifications');
    expect(introduction?.textContent?.trim()).toContain('will be available here');
  });
});
