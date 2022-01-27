import { Component } from '@angular/core';
import {FormGroup, FormControl } from '@angular/forms';
import { ProductService } from './services/product.service';
import { Router } from '@angular/router';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent {
  private isButtonVisible = true;
  title = 'MDAutomation';
  public Productdetails: FormGroup;
  constructor(public productservice: ProductService, private router: Router){
    this.Productdetails = new FormGroup({
      SiteCode: new FormControl(),
      FpGCAS: new FormControl()
    });
  }
  logout() {
    this.productservice.logout();
    this.router.navigate(['/'])
  }
  returnWelcome() {
    this.router.navigate(['/home']);
  }
}
