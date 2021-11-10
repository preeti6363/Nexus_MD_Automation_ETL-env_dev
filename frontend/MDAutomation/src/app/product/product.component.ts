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
  constructor(private productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(LOCAL_STORAGE) private storage: StorageService) { }
  // Column properties for Ag-Grid
  columnDefs = [
    { field: 'U_REFERENCEKEY', sortable: true, filter: true, checkboxSelection: true, headerName: 'Product ID (GCAS)',  resizable: true, suppressSizeToFit: true, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'PRODUCTDESC', sortable: true, filter: true, headerName: 'Product Description (SAP Description)', resizable: true, suppressSizeToFit: true },
    { field: 'SAMPLETYPEID', sortable: true, filter: true, headerName: 'Product Type (SAP Type)', resizable: true, suppressSizeToFit: true },
    { field: 'PRODUCTCLASSIFICATION', sortable: true, filter: true, headerName: 'Product Classification (Enovia Type)', resizable: true, suppressSizeToFit: true },
    { field: 'U_REVISIONNUMBER', sortable: true, filter: true, headerName: 'Revision Number (Version)', resizable: true, suppressSizeToFit: true },
    { field: 'U_ENOVIAPRODSTATUS', sortable: true, filter: true, headerName: 'Status (Enovia Status)', resizable: true, suppressSizeToFit: true }
  ];

  ngOnInit() {
    // Retrieve product data from backend through product service
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    // else if(!this.storage.get(this.ProductService.username)){
    //   console.log(this.ProductService.username)
    //   console.log(this.storage.get(this.ProductService.username))
    //   this.res = this.storage.get(this.ProductService.username)
    // }
    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      console.log('loading from local storage')
      console.log(this.storage.get(this.productservice.username))
      this.res = this.storage.get(this.productservice.username);

    }
    else if ((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
      console.log(this.res);
      this.res = this.productservice.getProductFrame();
      this.AuditTrailService.storeOnLocalStorage(this.productservice.username, this.res);
  }
  // else {
  //   console.log(this.res)
  // }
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
    // set selected product data, saving it in the service
    this.SelectedProd = selectedData;
    this.productservice.setProductSelect(this.SelectedProd);
    // this.ProductService.postTestMethod(this.SelectedProd)
    //   .subscribe(
    //     data => {
    //       this.body = data;
    //       console.log(this.body)
    //       this.ProductService.setProductSelect(this.body)
    //     }
    //   )
    // Navigate to new page
    this.router.navigate(['home/prod-select/prod/master-frame']);
  }
  returnWelcome() {
    this.router.navigate(['home/prod-select']);
  }
}
