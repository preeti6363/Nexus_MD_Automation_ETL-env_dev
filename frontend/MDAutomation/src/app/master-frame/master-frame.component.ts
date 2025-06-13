import {Component, OnInit, ViewChild, Inject, Injectable, numberAttribute} from '@angular/core';
import { Body } from '../model/body';
import { ProductService } from '../services/product.service';
import { ProductSelectComponent} from '../product-select/product-select.component';
import { FormControl, FormGroup } from '@angular/forms';
import { AgGridAngular } from 'ag-grid-angular';
import { Routes, RouterModule, Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {ColDef, GridApi, GridReadyEvent, RowNode, RowSelectedEvent} from 'ag-grid-community';

@Component({
  selector: 'app-master-frame',
  templateUrl: './master-frame.component.html',
  styleUrls: ['./master-frame.component.css']
})
export class MasterFrameComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  colResizeDefault: 'shift' = 'shift';
  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService) { }
   // Column properties for Ag-Grid
   columnDefs : ColDef[] =  [
     //{ field: '',  checkboxSelection: true, headerName: '', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
     { field: 'MASTER_GCAS', cellRenderer: this.checkseln.bind(this), sortable: true, filter: true, checkboxSelection: true, headerName: 'ENOV Master GCAS',  resizable: true, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'ENOV Master Rev', resizable: true, suppressSizeToFit: true,  width:120,minWidth:80},
    { field: 'S_NO',sortable: true, filter: true,  headerName: 'ENOV Spec No', resizable: true, suppressSizeToFit: true, width:120,minWidth:80},
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Generated Test ID', resizable: true, suppressSizeToFit: true, minWidth:315},
    { field: 'S_CHARACTERISTIC', sortable: true, filter: true,  headerName: 'ENOV Characteristic',  resizable: true, suppressSizeToFit: true, width:150,minWidth:100},
    { field: 'S_CHARACTERISTIC_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV Char Spec', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'S_APPLICATION', sortable: true, filter: true,  headerName: 'ENOV Application', resizable: true, suppressSizeToFit: true, width:100, minWidth:80},
    { field: 'S_TEST_METHOD_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV TM Specifics', resizable: true, suppressSizeToFit: true, minWidth: 1200},
    { field: 'S_TEST_GROUP', sortable: true, filter: true,  headerName: 'ENOV Test Group', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'PLANT_TESTING_LEVEL', sortable: true, filter: true,  headerName: 'ENOV Plnt Tsting', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    { field: 'REPORT_TYPE', sortable: true, filter: true,  headerName: 'ENOV Rep Type', resizable: true, suppressSizeToFit: true, width:120,minWidth:110},
    { field: 'RELEASE_CRITERIA', sortable: true, filter: true,  headerName: 'ENOV Rel Criteria', resizable: true, suppressSizeToFit: true, width:1600, minWidth:500, maxWidth:1600},
    { field: 'ACTION_REQUIRED', sortable: true, filter: true,  headerName: 'ENOV Action Req', resizable: true, suppressSizeToFit: true, width:120,minWidth:110},
    { field: 'CRITICALITY_FACTOR', sortable: true, filter: true,  headerName: 'ENOV Criticality Factor', resizable: true, suppressSizeToFit: true, width:100,minWidth:80},
    // { field: 'BAP_SAP_DESCRIPTION', sortable: true, filter: true,  headerName: 'ENOV Prod Description', resizable: true, suppressSizeToFit: true},
    // { field: 'tm_gcas', sortable: true, filter: true,  headerName: 'FP GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'RefKey', sortable: true, filter: true,  headerName: 'TM Ref Key', resizable: true, suppressSizeToFit: true,  width:130}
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
      //this.body.new_arr=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr');
      this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
      this.body.product_api_call=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
      this.productservice.postMasterFrame(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame', this.res.master_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame', this.res.tm_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_masterframe', this.res.new_arr_masterframe);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_new_arr', this.res.tm_new_arr);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-prod_frame_masterframe', this.res.prod_frame_masterframe);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-finished_product', this.res.finished_product);
        },
      )
  }}
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRows
    let storedRowIds
    if(this.storage.get(this.productservice.username+'-master_frame_selection')) {
      storedRowIds = this.storage.get(this.productservice.username+'-master_frame_selection')
      selectedRows = JSON.parse(storedRowIds);
    }
    params.api.forEachLeafNode( (Node: any) => {
      if (storedRowIds) {
        const selectNode = selectedRows.forEach(item => {
          // Perform operations on each item
          if(Node.id === item) {
            Node.setSelected(true);
          }
        });
      }
    })
  }
  onGridReady(params: any) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit()
    this.agGrid.api.sizeColumnsToFit()

    const allColumnIds: string[] = [];
    for(let x=0; x<this.columnDefs.length; x++){
      console.log(this.columnDefs[x]);
      //allColumnIds.push(this.columnDefs[x].field);
    }
    console.log(allColumnIds)
  }
  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setMasterFrame(this.SelectedTM);

    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame_selection', JSON.stringify(selectedRowIds));
    //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_frame_selection', JSON.stringify(this.agGrid.api.getSelectedRows()));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select']);
  }
}
