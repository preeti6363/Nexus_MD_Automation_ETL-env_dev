import { ChangeDetectionStrategy, Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';

import { ProductService } from '../../services/product.service';
import { SpecificationContainerComponent } from '../components/layout/specification-container/specification-container.component';
import { SpecificationSearchComponent } from '../components/search/specification-search.component';

@Component({
  selector: 'app-specification-search-page',
  standalone: true,
  imports: [SpecificationContainerComponent, SpecificationSearchComponent],
  template: `
    <app-specification-container [title]="'Specifications - Search'">
      <app-specification-search></app-specification-search>
    </app-specification-container>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationSearchPageComponent implements OnInit {
  constructor(
    private readonly productService: ProductService,
    private readonly router: Router
  ) {}

  ngOnInit(): void {
    if (!this.productService.token) {
      this.productService.logout();
      this.router.navigate(['/']);
    }
  }
}
