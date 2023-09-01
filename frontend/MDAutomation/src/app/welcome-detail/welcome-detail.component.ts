import { Component, OnInit, Injectable, Inject, APP_ID } from '@angular/core';
import { ProductService } from '../services/product.service';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AgGridAngular } from 'ag-grid-angular';

@Component({
  selector: 'app-welcome-detail',
  templateUrl: './welcome-detail.component.html',
  styleUrls: ['./welcome-detail.component.css']
})
export class WelcomeDetailComponent implements OnInit {
  res : any = [];
  private gridApi: any;
  username: any = '';
  loginForm: any = [];
  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService) { }

  ngOnInit(): void {
     console.log("wellcome details")
     this.loginForm=this.AuditTrailService.getFromLocalStorage('userid');
     if (this.loginForm){
      this.productservice.username=this.loginForm['user']
     }
     console.log(this.productservice.username)
     this.productservice.token = this.productservice.username
     const UserStr = this.storage.get(this.productservice.username);
     this.username = this.productservice.username;
     console.log(this.productservice.token)
     console.log(this.productservice.username)
    if (!this.productservice.token) {
      this.productservice.logout();
      this.router.navigate(['/']);
    }

  }
  gridOptions = {
    rowData: [],
  };
  onGridReady(params: any) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    // params.api.sizeColumnsToFit();
    this.gridApi = params.api;
  }
  routingWebPage() {
    console.log(this.storage.get(this.productservice.username))
    if((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/prod-select/prod']);
    }

    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('testMethods' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/prod-select/prod/master-frame/test-method']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_review' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('model_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load']);
    }
    else {
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/prod-select'])
    }
  }

}
