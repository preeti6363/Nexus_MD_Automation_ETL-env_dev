import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { LOCAL_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';

@Component({
  selector: 'app-master-method-match',
  templateUrl: './master-method-match.component.html',
  styleUrls: ['./master-method-match.component.css']
})
export class MasterMethodMatchComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errMsg: any = [];

  constructor(private productservice: ProductService, private router: Router, @Inject(LOCAL_STORAGE) private storage: StorageService, private AuditTrailService: AuditTrailService) { }
  columnDefs = [
    // { field: 'part_gcas', sortable: true, filter: true, checkboxSelection: true, headerName: 'Part GCAS', suppressSizeToFit: true, resizable: true, },
    // { field: 'part_type', sortable: true, filter: true,  headerName: 'Part Type', resizable: true, suppressSizeToFit: true},
    // { field: 'part_description', sortable: true, filter: true,  headerName: 'Part Description', resizable: true, suppressSizeToFit: true},
    { field: 'source_label_s_field', cellRenderer: this.checkseln.bind(this), sortable: true, checkboxSelection: true, filter: true,  headerName: 'Source Label(s)', suppressSizeToFit: false, editable: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    // { field: 'source_label_s_field', sortable: true, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: true, editable: true},
    { field: 'incoming_method_id', sortable: true, filter: true,  headerName: 'Incoming Method ID', resizable: true, suppressSizeToFit: true},
    { field: 'incoming_reportable_parameter', sortable: true, filter: true,  headerName: 'Incoming Reportable Parameter', resizable: true, suppressSizeToFit: true},
    { field: 'existing_method_id', sortable: true, filter: true,  headerName: 'Existing Method ID', resizable: true, suppressSizeToFit: true, editable: true},
    { field: 'existing_reportable_parameter', sortable: true, filter: true,  headerName: 'Existing Reportable Parameter', resizable: true, suppressSizeToFit: true, editable: true},
    { field: 'method_gcas', sortable: true, filter: true,  headerName: 'Method GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_GCAS', sortable: true, filter: true,  headerName: 'MASTER GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'MASTER VERSION', resizable: true, suppressSizeToFit: true}
  ];

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      // console.log('check1')
      this.res = this.storage.get(this.productservice.username);
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.storage.get(this.productservice.username);
    }
    else 
    {
    // Retrieve test method data from backend through product service
    this.body = this.productservice.getTMFrame();
    console.log('check2')
    // console.log(this.body,"tm comp")
    this.productservice.postMasterMatch(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username, this.res);
          
                },
                error => {
                  
                  this.errMsg = error;
                  
                  console.log(error,'antyhing');
                }        )
              }
    
  }

  onGridReady = (params: any) => {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    params.api.forEachLeafNode( (Node: any) => {
      
      if (Node.data.approve_match === 'Y'){
        Node.setSelected(true)
      }
    })
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    params.api.forEachLeafNode( (Node: any) => {
      Node.setSelected(Node.data.approve_match == 'Y');
    })
  }
  getSelectedRows() {
    // retrieve selected rows from UI grid
    console.log('click working')
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setMasterMatch(this.SelectedTM);
    // Navigate to new page
    this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
  }
  returnWelcome() {
    this.router.navigate(['home/prod-select/prod/master-frame/test-method']);
  }
}

