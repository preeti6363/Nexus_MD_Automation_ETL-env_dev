import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router } from '@angular/router';
import { EMPTY } from 'rxjs';

import { DatasetTabsComponent } from '../components/layout/dataset-tabs/dataset-tabs.component';
import { ProductService } from '../../services/product.service';
import { UploadDatasetPageComponent } from './upload-dataset-page.component';

describe('UploadDatasetPageComponent', () => {
  let fixture: ComponentFixture<UploadDatasetPageComponent>;

  it('renders route-level tabs selector', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate', 'parseUrl'], {
      url: '/home/dataset/upload',
      events: EMPTY
    });
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });
    router.parseUrl.and.returnValue({
      root: { children: { primary: { segments: [{ path: 'home' }, { path: 'dataset' }, { path: 'upload' }] } } }
    } as any);

    await TestBed.configureTestingModule({
      imports: [UploadDatasetPageComponent],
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

    fixture = TestBed.createComponent(UploadDatasetPageComponent);
    fixture.detectChanges();

    const tabsHost = fixture.nativeElement.querySelector('app-dataset-tabs');
    expect(tabsHost).not.toBeNull();
  });
});
