import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { ProductService } from '../../services/product.service';
import { DatasetHomeComponent } from '../components/layout/dataset-home/dataset-home.component';
import { DatasetHomePageComponent } from './dataset-home-page.component';

describe('DatasetHomePageComponent', () => {
  let fixture: ComponentFixture<DatasetHomePageComponent>;

  it('renders route-level dataset home selector', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });

    await TestBed.configureTestingModule({
      imports: [DatasetHomePageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService }
      ]
    })
      .overrideComponent(DatasetHomeComponent, {
        set: {
          imports: [],
          template: '<div class="dataset-home-stub"></div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(DatasetHomePageComponent);
    fixture.detectChanges();

    const datasetHomeHost = fixture.nativeElement.querySelector('app-dataset-home');
    expect(datasetHomeHost).not.toBeNull();
  });
});

