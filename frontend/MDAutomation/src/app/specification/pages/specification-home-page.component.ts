import { ChangeDetectionStrategy, Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';

import { ProductService } from '../../services/product.service';
import { SpecificationHomeComponent } from '../components/layout/specification-home/specification-home.component';

@Component({
  selector: 'app-specification-home-page',
  standalone: true,
  imports: [SpecificationHomeComponent],
  template: '<app-specification-home></app-specification-home>',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationHomePageComponent implements OnInit {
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
