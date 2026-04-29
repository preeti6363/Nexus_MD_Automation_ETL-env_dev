import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { of } from 'rxjs';

import { RecentRunsFacade } from '../facade/recent-runs.facade';
import { RecentRunsComponent } from '../components/recent-runs/recent-runs/recent-runs.component';
import { ProductService } from '../../services/product.service';
import { RecentRunsPageComponent } from './recent-runs-page.component';

describe('RecentRunsPageComponent', () => {
  let fixture: ComponentFixture<RecentRunsPageComponent>;

  it('renders route-level recent-runs selector', async () => {
    const router = jasmine.createSpyObj<Router>('Router', ['navigate']);
    const productService = jasmine.createSpyObj<ProductService>('ProductService', ['logout'], {
      token: 'TestUser'
    });
    const facadeStub = jasmine.createSpyObj('RecentRunsFacade', ['init', 'onPageChange', 'downloadRun'], {
      runs$: of([]),
      totalRecords$: of(0),
      loading$: of(false),
      rows$: of(30),
      first$: of(0)
    });

    await TestBed.configureTestingModule({
      imports: [RecentRunsPageComponent],
      providers: [
        { provide: Router, useValue: router },
        { provide: ProductService, useValue: productService }
      ]
    })
      .overrideComponent(RecentRunsComponent, {
        set: {
          imports: [],
          providers: [{ provide: RecentRunsFacade, useValue: facadeStub }],
          template: '<div class="recent-runs-stub"></div>'
        }
      })
      .compileComponents();

    fixture = TestBed.createComponent(RecentRunsPageComponent);
    fixture.detectChanges();

    const recentRunsHost = fixture.nativeElement.querySelector('app-recent-runs');
    expect(recentRunsHost).not.toBeNull();
  });
});
