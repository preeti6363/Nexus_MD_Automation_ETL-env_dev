import { Component, OnInit, Injectable, Inject, APP_ID } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AgGridAngular } from 'ag-grid-angular';
import { ParamMap, Router, ActivatedRoute } from '@angular/router';
import {environment} from '../../environments/environment';
@Component({
  selector: 'app-welcome-detail',
  templateUrl: './welcome-detail.component.html',
  styleUrls: ['./welcome-detail.component.css']
})
export class WelcomeDetailComponent implements OnInit {
  res : any = [];
  body : any = [];
  private gridApi: any;
  username: any = '';
  loginForm: any = [];
  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService,private route: ActivatedRoute) { }

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
     /*console.log("wellcome details ---"+this.storage.get('userid'))
     this.username=this.storage.get('userid');
     this.body="{ \"shortname\": \""+this.route.snapshot.queryParamMap.get('shortname')+"\", \"userid\": \""+this.storage.get('userid')+"\"}";
     //this.AuditTrailService.storeOnLocalStorage('userid',this.username);
    if(environment.skipSSO){
      this.AuditTrailService.storeOnLocalStorage('samltoken','saml_response');
      this.productservice.username='TestUser';
      this.productservice.token = 'TestUser';
      return;
    }

    if(!this.productservice.username){
       //get saml token from backend api
       this.productservice.getsamlresponseapi(this.body)
        .subscribe(
          data => {
            this.res = data;
            console.log('saml fetch success');
            this.AuditTrailService.storeOnLocalStorage('samltoken',this.res.saml_response);
            this.productservice.username=this.username;
            this.productservice.token = this.productservice.username;
          },
          error => {
            console.log('error in fetching token');
            this.productservice.logout();
            this.router.navigate(['/']);
          });
      }

     /*this.loginForm=this.AuditTrailService.getFromLocalStorage('userid');
     if (this.loginForm){
      this.productservice.username=this.loginForm['user']
     }*/

  }
  gridOptions = {
    rowData: [],
  };
  onGridReady(params: any) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    // params.api.sizeColumnsToFit();
    console.log('inside onGridReady');
    this.gridApi = params.api;
  }
  routingWebPage() {
    console.log(this.storage.get(this.productservice.username))
    if((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username))
    && (!this.storage.get(this.productservice.username+'-data_load'))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/enovia/prod-select/prod']);
    }

    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('testMethods' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/enovia/prod-select/prod/master-frame/test-method']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_review' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('true' == this.storage.get(this.productservice.username+'-data_load'))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load']);
    }
    else if ((this.storage.get(this.productservice.username)) && ('model_frame' in this.storage.get(this.productservice.username))) {
      this.res = this.storage.get(this.productservice.username);
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign']);
    }
    else {
      this.AuditTrailService.AuditFilter = false;
      this.router.navigate(['/home/enovia/prod-select'])
    }
  }

  public testIn() {
    console.log("hovering in sidebar");
  }
  public testOut() {
    console.log("hovering outside sidebar");
  }
}
