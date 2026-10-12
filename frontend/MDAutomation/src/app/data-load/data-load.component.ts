import { Component, OnInit } from '@angular/core';
import { Routes, RouterModule, Router } from '@angular/router';
import { ProductService } from '../services/product.service';
import { AuditTrailService } from '../services/audit-trail.service';

@Component({
  selector: 'app-data-load',
  templateUrl: './data-load.component.html',
  styleUrls: ['./data-load.component.css']
})
export class DataLoadComponent implements OnInit {
  SelectedProd: any = [];
  res: any = [];
  loadApproval: any = false;
  loading: any = false;
  isLoaded: any = false;
  loadSuccess: any = false;
  loadSuccessfull: any = false;
  MsgToDisplay = '';
  errorMsg = '';
  body: any = [];
  constructor(private productservice: ProductService, private router: Router,private AuditTrailService: AuditTrailService) { }

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-data_load','true');
  }

  beginTransformLoad() {
      console.log('begin Transform Load');
      // disable "begin" button
      this.loading = true;
      this.MsgToDisplay = '';
      // recall the selected product data
      this.SelectedProd = this.productservice.getMAFrame();
      // this.loadApproval = true;
      // include load request as part of this response
      this.SelectedProd.push(this.loadApproval);
      this.body.load_approval = this.SelectedProd
      this.body.tm_frame_masterReview=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_masterReview');
      this.body.new_arr_mastermatching=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_mastermatching');
      this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
      this.body.product_api_call=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
      this.body.prod_frame_masterframe=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-prod_frame_masterframe');
      this.body.matches=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-matches');
      this.body.finished_product=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-finished_product');
      const shortcut = this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-sampling-plan-shortcut');
      if (shortcut) {
        const shortcutDetails = JSON.parse(shortcut);
        this.productservice.postSamplingPlanShortcutLoad({
          username: this.productservice.username,
          sampling_plan_id: shortcutDetails.sampling_plan_id,
          load_approval: this.loadApproval,
        }).subscribe((data: any) => {
          this.res = data;
          this.loading = false;
          if (this.loadApproval && data.loaded) {
            this.MsgToDisplay = 'Load Successful';
            this.loadSuccessfull = true;
            this.AuditTrailService.clearStorageKey(this.productservice.username+'-sampling-plan-shortcut');
          } else {
            this.MsgToDisplay = 'Transformation Successful';
            this.isLoaded = true;
          }
        }, error => {
          this.loading = false;
          this.errorMsg = `Error: ${error?.error?.error ?? error?.message ?? 'Sampling Plan shortcut failed'}`;
          this.MsgToDisplay = 'Load Failed';
        });
        return;
      }
      // submit api request to finish transformation and begin load
      this.productservice.postTMSelected(this.body).subscribe((data) => {
        this.res = data;
        this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
        this.loadSuccess = true;
        if ((this.loadApproval) && !(this.res['Error_Unit_Suppler']) && !(this.res['Error_Supplier']) && !(this.res['Error_Unit'])) {
          this.MsgToDisplay = 'Load Successful';
          this.loadSuccessfull = true;
        }
        else if (this.res['Error_Unit_Suppler']){
          this.MsgToDisplay = this.res['Error_Unit_Suppler'];
          this.loading = false;
        }
        else if (this.res['Error_Supplier']){
          this.MsgToDisplay = this.res['Error_Supplier'];
          this.loading = false;
        }
        else if (this.res['Error_Unit']){
          this.MsgToDisplay = this.res['Error_Unit'];
          this.loading = false;
        }
        else {
          this.MsgToDisplay = 'Transformation Successful';
          this.isLoaded = !this.isLoaded;
        }
        this.loading = false;
        this.SelectedProd.pop();
      },
      error => {
        this.loading = false;
        if (error.error instanceof ErrorEvent) {
          this.errorMsg = `Error: ${error.error.message}`;
          this.MsgToDisplay = 'Load Failed';
      } else {
          this.errorMsg = `Error: ${error.message}`;
          this.MsgToDisplay = 'Load Failed';
        }
      });
  }

  toggleLoad(event: { target: { checked: any; }; }) {
      // variable passed into view variable (load_boolean)
      this.loadApproval = !this.loadApproval;
  }

  returnWelcome() {
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-sampling-plan-shortcut');
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign']);
  }

}
