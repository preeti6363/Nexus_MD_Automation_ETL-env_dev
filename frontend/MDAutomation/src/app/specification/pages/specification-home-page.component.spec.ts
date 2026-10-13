import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { ProductService } from '../../services/product.service';
import { SpecificationHomeComponent } from '../components/layout/specification-home/specification-home.component';
import { SpecificationHomePageComponent } from './specification-home-page.component';

describe('SpecificationHomePageComponent', () => {
  let fixture: ComponentFixture<SpecificationHomePageComponent>;

  it('renders route-level specification home selector for an authenticated user', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });

    await TestBed.configureTestingModule({
      imports: [SpecificationHomePageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService }
      ]
    })
      .overrideComponent(SpecificationHomeComponent, {
        set: {
          imports: [],
          template: '<div class="specification-home-stub"></div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationHomePageComponent);
    fixture.detectChanges();

    const specificationHomeHost = fixture.nativeElement.querySelector('app-specification-home');
    expect(specificationHomeHost).not.toBeNull();
  });

  it('logs out and redirects an unauthenticated user', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: null
    });

    await TestBed.configureTestingModule({
      imports: [SpecificationHomePageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService }
      ]
    })
      .overrideComponent(SpecificationHomeComponent, {
        set: {
          imports: [],
          template: '<div class="specification-home-stub"></div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(SpecificationHomePageComponent);
    fixture.detectChanges();

    expect(productService.logout).toHaveBeenCalled();
    expect(router.navigate).toHaveBeenCalledWith(['/']);
  });
});
