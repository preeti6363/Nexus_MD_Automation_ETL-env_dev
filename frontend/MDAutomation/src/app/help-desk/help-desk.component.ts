import {Component, OnInit} from '@angular/core';
import {ProductService} from '../services/product.service';
import {Router} from '@angular/router';
import {environment} from '../../environments/environment';

@Component({
  selector: 'help-desk',
  templateUrl: './help-desk.component.html',
  styleUrl: './help-desk.component.css'
})
export class HelpDeskComponent implements OnInit {
  constructor(public productservice: ProductService, public router: Router){}
  supporturl: any;
  ngOnInit() {
    this.supporturl = environment.supporturl;
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
  }
}
