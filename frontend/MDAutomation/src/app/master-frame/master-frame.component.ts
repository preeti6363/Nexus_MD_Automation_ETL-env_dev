import { Component, OnInit, ViewChild, Inject, Injectable } from '@angular/core';
import { Body } from '../model/body';
import { ProductService } from '../services/product.service';
import { ProductSelectComponent} from '../product-select/product-select.component';
import { FormControl, FormGroup } from '@angular/forms';
import { AgGridAngular } from 'ag-grid-angular';
import { Routes, RouterModule, Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { LOCAL_STORAGE, StorageService } from 'ngx-webstorage-service';


@Component({
  selector: 'app-master-frame',
  templateUrl: './master-frame.component.html',
  styleUrls: ['./master-frame.component.css']
})
export class MasterFrameComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];

  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(LOCAL_STORAGE) private storage: StorageService) { }
   // Column properties for Ag-Grid
   columnDefs = [
    { field: 'MASTER_GCAS', sortable: true, filter: true, checkboxSelection: true, headerName: 'ENOV Master GCAS', suppressSizeToFit: true, resizable: true, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'ENOV Master Rev', resizable: true, suppressSizeToFit: true},
    { field: 'S_NO',sortable: true, filter: true,  headerName: 'ENOV Spec No', resizable: true, suppressSizeToFit: true},
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Generated Test ID', resizable: true, suppressSizeToFit: true},
    { field: 'S_CHARACTERISTIC', sortable: true, filter: true,  headerName: 'ENOV Characteristic', resizable: true, suppressSizeToFit: true},
    { field: 'S_CHARACTERISTIC_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV Char Spec', resizable: true, suppressSizeToFit: true},
    { field: 'S_APPLICATION', sortable: true, filter: true,  headerName: 'ENOV Application', resizable: true, suppressSizeToFit: true},
    { field: 'S_TEST_METHOD_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV TM Specifics', resizable: true, suppressSizeToFit: true},
    { field: 'S_TEST_GROUP', sortable: true, filter: true,  headerName: 'ENOV Test Group', resizable: true, suppressSizeToFit: true},
    { field: 'PLANT_TESTING_LEVEL', sortable: true, filter: true,  headerName: 'ENOV Plnt Tsting', resizable: true, suppressSizeToFit: true},
    { field: 'REPORT_TYPE', sortable: true, filter: true,  headerName: 'ENOV Rep Type', resizable: true, suppressSizeToFit: true},
    { field: 'RELEASE_CRITERIA', sortable: true, filter: true,  headerName: 'ENOV Rel Criteria', resizable: true, suppressSizeToFit: true},
    { field: 'ACTION_REQUIRED', sortable: true, filter: true,  headerName: 'ENOV Action Req', resizable: true, suppressSizeToFit: true},
    { field: 'CRITICALITY_FACTOR', sortable: true, filter: true,  headerName: 'ENOV Criticality Factor', resizable: true, suppressSizeToFit: true},
    // { field: 'BAP_SAP_DESCRIPTION', sortable: true, filter: true,  headerName: 'ENOV Prod Description', resizable: true, suppressSizeToFit: true},
    // { field: 'tm_gcas', sortable: true, filter: true,  headerName: 'FP GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'RefKey', sortable: true, filter: true,  headerName: 'TM Ref Key', resizable: true, suppressSizeToFit: true}
  ];

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }

    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      console.log(this.storage.get(this.productservice.username))
      this.res = this.storage.get(this.productservice.username);
      // this.productservice.postTestMethod(this.res)
    }
    else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.storage.get(this.productservice.username);
    }
    else
    {
      // Retrieve test method data from backend through product service
      this.body.masterFrame = this.productservice.getProductSelect()
      console.log('getting data from local for product:');
      this.body.new_arr=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr');
      this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
      this.productservice.postMasterFrame(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master-frame', this.res.master_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame', this.res.tm_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_masterframe', this.res.new_arr_masterframe);
          //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr', this.res.new_arr);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_new_arr', this.res.tm_new_arr);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-prod_frame_masterframe', this.res.prod_frame_masterframe);
          //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-prod_frame', this.res.prod_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-finished_product', this.res.finished_product);
        },
      )
  }}
  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    console.log('selected rows:');
    console.log(selectedData);
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setMasterFrame(this.SelectedTM);
    // Navigate to new page
    this.router.navigate(['home/prod-select/prod/master-frame/test-method']);
  }
  returnWelcome() {
    this.router.navigate(['home/prod-select']);
  }

}
