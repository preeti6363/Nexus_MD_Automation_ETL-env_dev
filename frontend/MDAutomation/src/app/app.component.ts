import {Component, Inject } from '@angular/core';
import {FormGroup, FormControl } from '@angular/forms';
import { ProductService } from './services/product.service';
import {Router} from '@angular/router';
import {DOCUMENT} from '@angular/common';
import { environment } from 'src/environments/environment';
import { trigger, state, style, transition, animate } from '@angular/animations';
import { MatIconRegistry } from "@angular/material/icon";
import { DomSanitizer } from "@angular/platform-browser";
import {AuditTrailService} from './services/audit-trail.service';
import {SESSION_STORAGE, StorageService} from 'ngx-webstorage-service';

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
        width: '80px',
        opacity: 0.8
      })),
      transition('in => out', animate('400ms ease-in-out')),
      transition('out => in', animate('400ms ease-in-out'))
    ]),
  ]
})
export class AppComponent {
  public isExpanded = false;
  public expandedMenu: 'fpc' | 'material' | 'dataset' | 'specification' | null = null;
  public isButtonVisible = true;
  public menuState:string = 'out';
  public isLoggedIn:boolean;
  private isMenuHovered = false;
  private isMenuFocused = false;

  title = 'MDAutomation';
  public Productdetails: FormGroup;
  constructor(public productservice: ProductService, public router: Router,@Inject(DOCUMENT) private document: Document,
              private matIconRegistry: MatIconRegistry,
              private domSanitizer: DomSanitizer,  private AuditTrailService: AuditTrailService,@Inject(SESSION_STORAGE) private storage: StorageService){

    this.matIconRegistry.addSvgIcon(
      "mdAutomationIcon",
      this.domSanitizer.bypassSecurityTrustResourceUrl("../assets/MDAutomationIcon.png")
    );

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
  tabSwitch(url: string){
    this.router.navigate([url]);
  }
  public setMenuHovered(hovered: boolean): void {
    this.isMenuHovered = hovered;
    this.updateMenuExpansion();
  }
  public onMenuFocusIn(): void {
    this.isMenuFocused = true;
    this.updateMenuExpansion();
  }
  public onMenuFocusOut(event: FocusEvent): void {
    this.isMenuFocused = event.currentTarget instanceof HTMLElement &&
      event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget);
    this.updateMenuExpansion();
  }
  private updateMenuExpansion(): void {
    this.isExpanded = this.isMenuHovered || this.isMenuFocused;
    this.menuState = this.isExpanded ? 'in' : 'out';
  }
  public toggleMenu(menu: 'fpc' | 'material' | 'dataset' | 'specification'): void {
    this.expandedMenu = this.expandedMenu === menu ? null : menu;
  }
  public checkLogin() : boolean{
    if(this.storage.get('samltoken') === null || this.storage.get('samltoken') == undefined){
      return false;
    } else{
      return true;
    }
  }
}
