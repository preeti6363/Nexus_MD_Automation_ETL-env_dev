import {Component, OnInit, ViewEncapsulation} from '@angular/core';
import {ProductService} from '../services/product.service';
import {Router} from '@angular/router';

@Component({
  selector: 'material',
  templateUrl: './material.component.html',
  styleUrl: './material.component.css',
  encapsulation: ViewEncapsulation.None
})
export class MaterialComponent implements OnInit{
  constructor(public productservice: ProductService,public router: Router){}
  ngOnInit() {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
  }
}
