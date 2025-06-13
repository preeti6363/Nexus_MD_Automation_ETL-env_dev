import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import {mastermethodmatch, mastermethodmatchseletion} from '../model/body';

@Component({
  selector: 'app-master-method-match',
  templateUrl: './master-method-match.component.html',
  styleUrls: ['./master-method-match.component.css']
})
export class MasterMethodMatchComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errMsg: any = [];
  constructor(private productservice: ProductService, private router: Router, @Inject(SESSION_STORAGE) private storage: StorageService, private AuditTrailService: AuditTrailService) { }
  columnDefs = [
    // { field: '', headerName: '', cellRenderer: this.checkseln.bind(this), checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true},
    { field: 'MASTER_GCAS', cellRenderer: this.checkseln.bind(this), sortable: true, filter: true,  headerName: 'Master GCAS', resizable: true, suppressSizeToFit: true, checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, minWidth:100, width: 130},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'Master Rev', resizable: true, suppressSizeToFit: true, minWidth:70, width: 70},
    { field: 'source_label_s_field', sortable: true, checkboxSelection: false, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: true, editable: true, headerCheckboxSelection: false, headerCheckboxSelectionFilteredOnly: false, minWidth:100, width: 200,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'incoming_method_id', sortable: true, filter: true,  headerName: 'ENOV Method ID', resizable: true, suppressSizeToFit: true, minWidth:100, width: 380},
    { field: 'incoming_reportable_parameter', sortable: true, filter: true,  headerName: 'ENOV Reportable Parameter', resizable: true, suppressSizeToFit: true, minWidth:100, width: 200},
    { field: 'existing_method_id', sortable: true, filter: true,  headerName: 'NEXUS Method ID', resizable: true, suppressSizeToFit: true, editable: true, minWidth:100, width: 310,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'existing_reportable_parameter', sortable: true, filter: true,  headerName: 'NEXUS Reportable Parameter', resizable: true, suppressSizeToFit: true, editable: true, minWidth:200, width: 300,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    // { field: 'method_gcas', sortable: true, filter: true,  headerName: 'Method GCAS', resizable: true, suppressSizeToFit: true},
  ];

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
    }
    else if((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.storage.get(this.productservice.username);
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.test_methods = this.productservice.getTMFrame();
    this.body.tm_frame_testmethod=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_testmethod');
    this.body.new_arr_masterframe=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_masterframe');
    this.body.product_load=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_load');
    this.body.product_api_call=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-product_api_call');
    this.productservice.postMasterMatch(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match', this.res.master_match);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_match_keys', this.res.tm_match_keys);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-tm_frame_mastermatching', this.res.tm_frame_mastermatching);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-new_arr_mastermatching', this.res.new_arr_mastermatching);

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
      Node.setSelected(Node.data.approve_match == 'Y');
    })
  }
  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setMasterMatch(this.SelectedTM);

    const selectionMap = new mastermethodmatchseletion();
    selectedNodes.forEach(obj => {
      const myMap = new mastermethodmatch();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.existing_method_id=obj.data.existing_method_id;
      myMap.existing_reportable_parameter=obj.data.existing_reportable_parameter;
      selectionMap.mastermethodmatch.push(myMap)
    });
    console.log(selectionMap)
    this.productservice.setMasterMethodMatchSelection(selectionMap)
    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_method_match_selection', JSON.stringify(selectedRowIds));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method']);
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRows
    let storedRowIds
    let selectedRowsData
    if(this.storage.get(this.productservice.username+'-master_method_match_selection')) {
      storedRowIds = this.storage.get(this.productservice.username+'-master_method_match_selection')
      selectedRows = JSON.parse(storedRowIds);
      selectedRowsData=this.productservice.getMasterMethodMatchSelection()
      console.log(selectedRowsData)
    }
    params.api.forEachLeafNode( (Node: any) => {
      if (storedRowIds) {
        selectedRowsData.mastermethodmatch.forEach(item1 => { if(Node.id == item1.id) {
          Node.setDataValue('source_label_s_field',item1.sourceLabel)
          Node.setDataValue('existing_method_id',item1.existing_method_id)
          Node.setDataValue('existing_reportable_parameter',item1.existing_reportable_parameter)
          Node.setSelected(true);
        }
        })
      }
    })
  }
}

