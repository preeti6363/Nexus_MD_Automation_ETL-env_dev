import { Component,Inject } from '@angular/core';
import {FormGroup, FormControl } from '@angular/forms';
import { ProductService } from './services/product.service';
import { Router } from '@angular/router';
import {DOCUMENT} from '@angular/common';
import { environment } from 'src/environments/environment';
import { trigger, state, style, transition, animate } from '@angular/animations';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css'],
  animations: [
    trigger('slideInOut', [
      state('in', style({
        width: '250px',
        opacity: 1
      })),
      state('out', style({
        width: '60px',
        opacity: 0.8
      })),
      transition('in => out', animate('400ms ease-in-out')),
      transition('out => in', animate('400ms ease-in-out'))
    ]),
  ]
})
export class AppComponent {
  public isExpanded = false;
  public isButtonVisible = true;
  public menuState:string = 'out';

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
    this.document.location.href = environment.logoutUrl;
    //this.router.navigate(['/'])
  }
  returnWelcome() {
    this.router.navigate(['/home']);
  }

  public toggle() {
    console.log("hovering in sidebar");
    this.isExpanded = !this.isExpanded;
    this.menuState = this.menuState === 'out' ? 'in' : 'out';
  }
}
