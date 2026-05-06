import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';

import { DatasetTabsComponent } from '../components/layout/dataset-tabs/dataset-tabs.component';
import { ProductService } from '../../services/product.service';

@Component({
  selector: 'app-upload-dataset-page',
  standalone: true,
  imports: [DatasetTabsComponent],
  template: '<app-dataset-tabs></app-dataset-tabs>'
})
export class UploadDatasetPageComponent implements OnInit {
  constructor(
    private readonly productservice: ProductService,
    private readonly router: Router
  ) {}

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout();
      this.router.navigate(['/']);
    }
  }
}

