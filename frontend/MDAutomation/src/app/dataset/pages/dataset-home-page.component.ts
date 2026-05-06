import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';

import { ProductService } from '../../services/product.service';
import { DatasetHomeComponent } from '../components/layout/dataset-home/dataset-home.component';

@Component({
  selector: 'app-dataset-home-page',
  standalone: true,
  imports: [DatasetHomeComponent],
  template: '<app-dataset-home></app-dataset-home>'
})
export class DatasetHomePageComponent implements OnInit {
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

