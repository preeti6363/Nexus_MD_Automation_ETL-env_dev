import { Component, OnInit, ViewChild, Inject, Injectable } from '@angular/core';
import { Body } from '../model/body';
import { ProductService } from '../services/product.service';
import { ProductSelectComponent} from '../product-select/product-select.component';
import { FormControl, FormGroup } from '@angular/forms';
import { AgGridAngular } from 'ag-grid-angular';
import { Routes, RouterModule, Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {RowSelectedEvent} from 'ag-grid-community';

@Component({
  selector: 'app-testmethod-select',
  templateUrl: './testmethod-select.component.html',
  styleUrls: ['./testmethod-select.component.css']
})
export class TestmethodSelectComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  isAlreadyLoaded: boolean= false;
  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService) { }
  // Column properties for Ag-Grid
  columnDefs = [
    { field: '', cellRenderer: this.checkseln.bind(this), checkboxSelection: true, headerName: '', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    //{ field: 'S_GCAS', sortable: true, filter: true, checkboxSelection: true, headerName: 'ENOV Master GCAS', suppressSizeToFit: true, resizable: true, sort: 'asc', headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'S_GCAS', sortable: true, filter: true, headerName: 'ENOV Part GCAS', resizable: true, suppressSizeToFit: true, minWidth:100, width:120},
    { field: 'BAP_TYPE', sortable: true, filter: true,  headerName: 'ENOV Prod Type', resizable: true, suppressSizeToFit: true, minWidth:100, width: 120},
    { field: 'BAP_SAP_DESCRIPTION', sortable: true, filter: true,  headerName: 'ENOV Prod Description', resizable: true, suppressSizeToFit: true, minWidth:100, width: 210},
    { field: 'S_NO',sortable: true, filter: true,  headerName: 'ENOV Spec No', resizable: true, suppressSizeToFit: true,minWidth: 60, width: 80},
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Generated Test Method ID', resizable: true, suppressSizeToFit: true,width: 400, minWidth:320},
    { field: 'S_CHARACTERISTIC', sortable: true, filter: true,  headerName: 'ENOV Characteristic', resizable: true, suppressSizeToFit: true,width: 120},
    { field: 'S_CHARACTERISTIC_SPECIFICS', sortable: true, filter: true,  headerName: 'ENOV Char Spec', resizable: true, suppressSizeToFit: true,minWidth:80, width:100},
    { field: 'S_APPLICATION', sortable: true, filter: true,  headerName: 'ENOV Application', resizable: true, suppressSizeToFit: true,minWidth:100, width: 155},
    { field: 'S_TEST_METHOD_SPECIFICS', sortable: true, filter: true,  headerName: 'Enovia TM Specifics', resizable: false, suppressSizeToFit: true,minWidth: 400, width: 560},
    { field: 'S_TEST_GROUP', sortable: true, filter: true,  headerName: 'ENOV Test Group', resizable: true, suppressSizeToFit: true,minWidth:100, width: 155},
    { field: 'PLANT_TESTING_LEVEL', sortable: true, filter: true,  headerName: 'ENOV Plnt Tsting', resizable: true, suppressSizeToFit: true,minWidth:100, width: 155},
    { field: 'REPORT_TYPE', sortable: true, filter: true,  headerName: 'ENOV Rep Type', resizable: true, suppressSizeToFit: true,minWidth:100, width: 110},
    { field: 'RELEASE_CRITERIA', sortable: true, filter: true,  headerName: 'ENOV Rel Criteria', resizable: false, suppressSizeToFit: true, width:450, maxWidth:600, minWidth: 400},
    { field: 'ACTION_REQUIRED', sortable: true, filter: true,  headerName: 'ENOV Action Req', resizable: true, suppressSizeToFit: true,minWidth:100, width: 100},
    { field: 'CRITICALITY_FACTOR', sortable: true, filter: true,  headerName: 'ENOV Criticality Factor', resizable: true, suppressSizeToFit: true,minWidth:100, width: 110},
    { field: 'RefKey', sortable: true, filter: true,  headerName: 'TM Ref Key', resizable: true, suppressSizeToFit: true,minWidth:100, width: 130},
    { field: 'MASTER_GCAS', sortable: true, filter: true,  headerName: 'ENOV Master GCAS', resizable: true, suppressSizeToFit: true,minWidth:100, width: 155},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'ENOV Master Rev', resizable: true, suppressSizeToFit: true,minWidth:100, width: 155}
  ];

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }

    else if ((this.storage.get(this.productservice.username)) && ('testMethods' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
      // this.productservice.postTestMethod(this.res)
    }
    else if ((this.storage.get(this.productservice.username)) && ('testMethods' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues
    }
    else
    {
      // Retrieve test method data from backend through product service
      this.body.master_frame = this.productservice.getMasterFrame()
      this.body.tm_frame=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame');
      this.body.new_arr_masterframe=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_masterframe');
      this.body.tm_new_arr=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_new_arr');
      this.body.prod_frame_masterframe=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-prod_frame_masterframe');
      this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');

      this.productservice.postTestMethod(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-test-method', this.res.testMethods);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_testmethod', this.res.tm_frame_testmethod);
                },
      )
  }}

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
        params.api.sizeColumnsToFit();
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setTMFrame(this.SelectedTM);
    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-test_method_selection', JSON.stringify(selectedRowIds));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match']);
  }

  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame']);
  }
  onRowSelected(event) {
    console.log("row " + event.node.data + " selected = " + event.node.selected);
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setTMFrame(this.SelectedTM);
    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.clearStorageKey(this.productservice.username+'-test_method_selection')
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-test_method_selection', JSON.stringify(selectedRowIds));
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRows
    let storedRowIds
    if(this.storage.get(this.productservice.username+'-test_method_selection')) {
      storedRowIds = this.storage.get(this.productservice.username+'-test_method_selection')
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
      } else {
      Node.setSelected(Node.data.MASTER_GCAS != '');
      }
    })
  }
}

