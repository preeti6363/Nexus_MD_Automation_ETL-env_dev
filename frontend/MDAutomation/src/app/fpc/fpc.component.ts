import { Component, OnInit, Injectable, Inject, APP_ID } from '@angular/core';
import { ParamMap, Router, ActivatedRoute } from '@angular/router';
import {ProductService} from '../services/product.service';

@Component({
  selector: 'fpc',
  templateUrl: './fpc.component.html',
  styleUrl: './fpc.component.css'
})
export class FpcComponent implements OnInit {
  constructor(public productservice: ProductService, public router: Router){}
  ngOnInit() {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
  }
}
