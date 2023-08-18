import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';

@Component({
  selector: 'app-model-assign',
  templateUrl: './model-assign.component.html',
  styleUrls: ['./model-assign.component.css']
})
export class ModelAssignComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errorMsg: any = '';
  errMsg: any = '';

  constructor(private productservice: ProductService, private router: Router, @Inject(SESSION_STORAGE) private storage: StorageService, private AuditTrailService: AuditTrailService) { }
  columnDefs = [
    { field: 'WORKITEMID', editable: true , sortable: true, filter: true,  headerName: 'Model ID', resizable: true, suppressSizeToFit: false, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, checkboxSelection: true},
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Test Method ID', resizable: true, suppressSizeToFit: false}
  ];


  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }

    else if ((this.storage.get(this.productservice.username)) && ('model_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
      this.productservice.postTestMethod(this.res)
    }
    else if((this.storage.get(this.productservice.username)) && ('model_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
    // Retrieve test method data from backend through product service
    console.log('data:');
    console.log(this.productservice.res.productSampleId);
    this.body.review_frame = this.productservice.getReviewFrame()
    this.body.new_arr_mastermatching=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_mastermatching');
    this.body.master_tmrev=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-master_tmrev');
    this.body.tm_frame_masterReview=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_masterReview');
    this.productservice.postMatchAssign(this.body)
      .subscribe(
        data => {
          this.res = data;
          if (this.res['Error_DuplicateIDs']){
            this.errMsg = this.res['Error_DuplicateIDs'];
            // this.router.navigate(['home/prod-select']);
          }
          else {
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-model-assign', this.res.model_frame);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_for_model_match', this.res.tm_frame_for_model_match);
          }
                },
                error => {
                  if (error.error instanceof ErrorEvent) {
                    this.errorMsg = `Error: ${error.error.message}`;
                    // this.loading = false;
                    // this.ProductDetails.enable();
                    // this.ProductDetails.reset();
                    console.log(this.errorMsg);
                  }}

      )
                }
  }

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    console.log(selectedNodes)
    // const selectedData = selectedNodes;
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    // console.log(this.SelectedTM)
    console.log(selectedData)
    this.productservice.setMAFrame(this.SelectedTM);
    // Navigate to new page
    this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load']);
  }
  returnWelcome() {
    this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review']);
  }

}
