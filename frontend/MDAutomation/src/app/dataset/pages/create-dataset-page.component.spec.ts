import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router } from '@angular/router';
import { EMPTY } from 'rxjs';

import { DatasetTabsComponent } from '../components/layout/dataset-tabs/dataset-tabs.component';
import { ProductService } from '../../services/product.service';
import { CreateDatasetPageComponent } from './create-dataset-page.component';

describe('CreateDatasetPageComponent', () => {
  let fixture: ComponentFixture<CreateDatasetPageComponent>;

  it('renders route-level tabs selector', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate', 'parseUrl'], {
      url: '/home/dataset/create',
      events: EMPTY
    });
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });
    router.parseUrl.and.returnValue({
      root: { children: { primary: { segments: [{ path: 'home' }, { path: 'dataset' }, { path: 'create' }] } } }
    } as any);

    await TestBed.configureTestingModule({
      imports: [CreateDatasetPageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ActivatedRoute, useValue: {} },
        { provide: ProductService, useValue: productService }
      ]
    })
      .overrideComponent(DatasetTabsComponent, {
        set: {
          imports: [],
          template: '<div class="dataset-tabs-stub"></div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(CreateDatasetPageComponent);
    fixture.detectChanges();

    const tabsHost = fixture.nativeElement.querySelector('app-dataset-tabs');
    expect(tabsHost).not.toBeNull();
  });
});
