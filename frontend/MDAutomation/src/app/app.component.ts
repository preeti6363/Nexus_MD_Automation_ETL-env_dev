import { Component,Inject } from '@angular/core';
import {FormGroup, FormControl } from '@angular/forms';
import { ProductService } from './services/product.service';
import { Router } from '@angular/router';
import {DOCUMENT} from '@angular/common';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent {
  private isButtonVisible = true;
  title = 'MDAutomation';
  public Productdetails: FormGroup;
  constructor(public productservice: ProductService, private router: Router,@Inject(DOCUMENT) private document: Document){
    this.Productdetails = new FormGroup({
      SiteCode: new FormControl(),
      FpGCAS: new FormControl()
    });
  }
  logout() {
    this.productservice.logout();
    this.document.location.href = "https://fedauthtst.pg.com/idp/startSLO.ping?TargetResource=https://fedauthtst.pg.com/ext/logout";
    //this.router.navigate(['/'])
  }
  returnWelcome() {
    this.router.navigate(['/home']);
  }
}
