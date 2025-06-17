import { Component, OnInit, ViewChild, Inject, Injectable } from '@angular/core';
import { Body } from '../model/body';
import { ProductService } from '../services/product.service';
import { ProductSelectComponent} from '../product-select/product-select.component';
import { FormControl, FormGroup } from '@angular/forms';
import { AgGridAngular } from 'ag-grid-angular';
import { Routes, RouterModule, Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {ColDef} from 'ag-grid-community';

@Component({
  selector: 'app-product',
  templateUrl: './product.component.html',
  styleUrls: ['./product.component.css']
})
export class ProductComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedProd: any = [];
  public data: any = [];
  errorMsg = '';
  constructor(private productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService) { }
  // Column properties for Ag-Grid
  columnDefs : ColDef[] = [
    { field: 'U_REFERENCEKEY', sortable: true, filter: true, checkboxSelection: true, headerName: 'Part GCAS',  resizable: true, suppressSizeToFit: false, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, minWidth: 150},
    { field: 'SAMPLETYPEID', sortable: true, filter: true, headerName: 'Part Type', resizable: true, suppressSizeToFit: false },
    { field: 'PRODUCTCLASSIFICATION', sortable: true, filter: true, headerName: 'Part Classification', resizable: true, suppressSizeToFit: false },
    { field: 'PRODUCTDESC', sortable: true, filter: true, headerName: 'Part Description', resizable: true, suppressSizeToFit: false },
    { field: 'U_REVISIONNUMBER', sortable: true, filter: true, headerName: 'Part Revision', resizable: true, suppressSizeToFit: true },
    { field: 'U_ENOVIAPRODSTATUS', sortable: true, filter: true, headerName: 'ENOV Status', resizable: true, suppressSizeToFit: true }
  ];

  ngOnInit() {
    // Retrieve product data from backend through product service
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }

    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);

    }
    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
      this.res = this.productservice.getProductFrame();
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-product_load', this.res.product_load);
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-product_api_call', this.res.product_api_call);
    }
}

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
  }

  isSelected() {
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    if(selectedData.length==0){
      return false;
    } else {
      return true;
    }
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    let finishedItem=0;
    let formulationItem=0;
    for(let i=0; i<selectedData.length; i++){
      if(selectedData[i].SAMPLETYPEID==='Finished'){
        finishedItem++;
      }
      if(selectedData[i].PRODUCTCLASSIFICATION==='Formulation Part'){
        formulationItem++;
      }
    }
    if((finishedItem==1 || finishedItem>1) && formulationItem<1){
      this.errorMsg = 'Please select Formulation Part with Finished Product Part Type!!!';
      return;
    }
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-test_method_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-master_frame_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-master_sme_review_selection');
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-method_match_selection');
    this.productservice.resetSelections();

    // set selected product data, saving it in the service
    this.SelectedProd = selectedData;
    this.productservice.setProductSelect(this.SelectedProd);
    this.router.navigate(['home/enovia/prod-select/prod/master-frame']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select']);
  }
}
