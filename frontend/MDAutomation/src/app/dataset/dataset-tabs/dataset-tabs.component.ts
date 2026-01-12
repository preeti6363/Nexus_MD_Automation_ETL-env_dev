import {ChangeDetectorRef, Component, OnInit} from '@angular/core';
import {ProductService} from '../../services/product.service';
import {Router} from '@angular/router';

@Component({
  selector: 'app-dataset-tabs',
  templateUrl: './dataset-tabs.component.html',
  styleUrl: './dataset-tabs.component.css'
})
export class DatasetTabsComponent implements OnInit {
  selectedTab = 0;

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    this.cdr.detectChanges();
  }

  constructor(public productservice: ProductService,
              public router: Router,
              private cdr: ChangeDetectorRef
  ) {
    if (this.router.url == '/home/create-dataset/batch-upload') {
      this.selectedTab = 0;
    } else {
      this.selectedTab = 1;
    }
  }

}
