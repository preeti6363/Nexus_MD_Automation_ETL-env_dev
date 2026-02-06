import {ChangeDetectorRef, Component, OnInit} from '@angular/core';
import {ProductService} from '../../services/product.service';
import {Router} from '@angular/router';

@Component({
  selector: 'app-dataset-tabs',
  templateUrl: './dataset-tabs.component.html',
  styleUrl: './dataset-tabs.component.scss'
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
    if (this.router.url == '/home/dataset/upload') {
      this.selectedTab = 1;
    } else {
      this.selectedTab = 0;
    }
  }

}
