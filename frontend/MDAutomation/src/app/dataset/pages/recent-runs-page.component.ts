import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';

import { RecentRunsComponent } from '../components/recent-runs/recent-runs/recent-runs.component';
import { ProductService } from '../../services/product.service';

@Component({
  selector: 'app-recent-runs-page',
  standalone: true,
  imports: [RecentRunsComponent],
  template: '<app-recent-runs></app-recent-runs>'
})
export class RecentRunsPageComponent implements OnInit {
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

