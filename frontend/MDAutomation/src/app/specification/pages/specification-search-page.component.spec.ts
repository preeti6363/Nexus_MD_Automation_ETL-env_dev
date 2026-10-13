import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { of } from 'rxjs';

import { ProductService } from '../../services/product.service';
import { SpecificationSearchComponent } from '../components/search/specification-search.component';
import { SpecificationSearchFacade } from '../facade/specification-search.facade';
import { SpecificationSelectionsFacade } from '../facade/specification-selections.facade';
import { SpecificationSearchPageComponent } from './specification-search-page.component';

describe('SpecificationSearchPageComponent', () => {
  let fixture: ComponentFixture<SpecificationSearchPageComponent>;

  it('renders the Specification Search container title', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });
    const facade = jasmine.createSpyObj<SpecificationSearchFacade>('SpecificationSearchFacade', ['search', 'onPageChange'], {
      results$: of(null),
      loading$: of(false),
      first$: of(0),
      rows$: of(50)
    });

    await TestBed.configureTestingModule({
      imports: [SpecificationSearchPageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService },
        { provide: SpecificationSelectionsFacade, useValue: { state$: of({ specifications: [], title: '' }) } }
      ]
    })
      .overrideComponent(SpecificationSearchComponent, {
        set: { providers: [{ provide: SpecificationSearchFacade, useValue: facade }] }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationSearchPageComponent);
    fixture.detectChanges();

    const title: HTMLDivElement | null = fixture.nativeElement.querySelector('.title');
    expect(title?.textContent?.trim()).toBe('Specifications - Search');
    expect(fixture.nativeElement.querySelector('app-specification-search')).not.toBeNull();
  });

  it('logs out and redirects an unauthenticated user', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: null
    });
    const facade = jasmine.createSpyObj<SpecificationSearchFacade>('SpecificationSearchFacade', ['search', 'onPageChange'], {
      results$: of(null),
      loading$: of(false),
      first$: of(0),
      rows$: of(50)
    });

    await TestBed.configureTestingModule({
      imports: [SpecificationSearchPageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService },
        { provide: SpecificationSelectionsFacade, useValue: { state$: of({ specifications: [], title: '' }) } }
      ]
    })
      .overrideComponent(SpecificationSearchComponent, {
        set: { providers: [{ provide: SpecificationSearchFacade, useValue: facade }] }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationSearchPageComponent);
    fixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(router.navigate).toHaveBeenCalledWith(['/']);
  });
});
