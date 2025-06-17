import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {mastermethodmatch, mastermethodmatchseletion, smereview, smereviewseletion} from '../model/body';

@Component({
  selector: 'app-sme-review',
  templateUrl: './sme-review.component.html',
  styleUrls: ['./sme-review.component.css']
})
export class SmeReviewComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedRev: any = [];
  errMsg: any = '';

  constructor(private productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService) { }
  columnDefs = [
    { field: '', headerName: '', checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, cellRenderer: this.checkseln.bind(this)},
    { field: 'JoinKey', sortable: true, filter: true,  headerName: 'Part GCAS', resizable: true, suppressSizeToFit: false},
    { field: 'PART_TYPE', sortable: true, filter: true,  headerName: 'Part Type', resizable: true, suppressSizeToFit: false},
    { field: 'source_label_s_field', sortable: true, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: false, editable: true,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'TestMethodID', editable: true , sortable: true, filter: true,  headerName: 'Test Method ID', resizable: true, suppressSizeToFit: false,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'TestMethodDesc', editable: true ,sortable: true, filter: true,  headerName: 'Test Method Desc', resizable: true, suppressSizeToFit: false,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'Parameter_Consumable_Instrument', editable: true ,sortable: true, filter: true,  headerName: 'Parameter ID', resizable: true, suppressSizeToFit: false,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'RefKey', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Number', resizable: true, suppressSizeToFit: false,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'Refsys', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Source', resizable: true, suppressSizeToFit: false,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
   ];

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else if ((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.storage.get(this.productservice.username);
    }
    else if((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.tm_frame_masterReview=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame_masterReview');
    this.body.master_review=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-master_review');
    this.productservice.postSMEReview(this.body)
      .subscribe(
        data => {
          this.res = data;
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-sme-review', this.res.review_frame);
          this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_tmrev', this.res.master_tmrev);
          if (this.res['MethodMatchError']){
            this.errMsg = this.res['MethodMatchError'];
            // this.router.navigate(['home/prod-select']);
          }
                },
                error => {
                  this.errMsg = `Error: ${error.error.message}`;
                  }
      )
              }
  }

  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    params.api.forEachLeafNode( (Node: any) => {
      Node.setSelected(Node.data.approve_match == 'Y');
    })
      params.forEachNode((row: { id: any; }, index: any) => {
        params.getRowNode(row.id).selectThisNode(true);
      });

    let selectedRows
    let storedRowIds
    let selectedRowsData
    if(this.storage.get(this.productservice.username+'-sme_review_selection')) {
      storedRowIds = this.storage.get(this.productservice.username+'-sme_review_selection')
      selectedRows = JSON.parse(storedRowIds);
      selectedRowsData=this.productservice.getSmeReviewSelection()
    }
    params.api.forEachLeafNode( (Node: any) => {
      if (storedRowIds) {
        selectedRowsData.smereview.forEach(item1 => { if(Node.id == item1.id) {
          Node.setDataValue('source_label_s_field',item1.sourceLabel)
          Node.setDataValue('testMethodID',item1.testMethodID)
          Node.setDataValue('testMethodDesc',item1.testMethodDesc)
          Node.setDataValue('parameterConsumableInstrument',item1.parameterConsumableInstrument)
          Node.setDataValue('refKey',item1.refKey)
          Node.setDataValue('refsys',item1.refsys)
          Node.setSelected(true);
        }
        })
      }
    })
  }

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    // params.api.sizeColumnsToFit();
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // const selectedData = selectedNodes;
    // set selected product data, saving it in the service
    this.SelectedRev = selectedData;
    this.productservice.setReviewFrame(this.SelectedRev);
    const selectionMap = new smereviewseletion();
    selectedNodes.forEach(obj => {
      const myMap = new smereview();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.testMethodID=obj.data.TestMethodID;
      myMap.testMethodDesc=obj.data.TestMethodDesc;
      myMap.parameterConsumableInstrument=obj.data.Parameter_Consumable_Instrument;
      myMap.refKey=obj.data.RefKey;
      myMap.refsys=obj.data.Refsys;
      selectionMap.smereview.push(myMap)
    });
    this.productservice.setSmeReviewSelection(selectionMap)

    const selectedRowIds = selectedNodes.map(node => node.id);
    this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-sme_review_selection', JSON.stringify(selectedRowIds));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
  }

}

