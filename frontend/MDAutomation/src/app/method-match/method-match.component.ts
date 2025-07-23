import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { AuditTrailService } from '../services/audit-trail.service';
import {GridReadyEvent} from 'ag-grid-community';
import { mastermethodmatch, mastermethodmatchseletion } from '../model/body';

@Component({
  selector: 'app-method-match',
  templateUrl: './method-match.component.html',
  styleUrls: ['./method-match.component.css']
})
export class MethodMatchComponent implements OnInit {
  panelOpenState: boolean = false;
  allExpandState = false;
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedTM: any = [];
  errMsg: any = [];
  errorDefault: any = [];
  isGridAPIReady: any = true;
  components: any;
  savedErrResp : any = [];
  modifiedResp : any = [];
  constructor(private productservice: ProductService, private router: Router, @Inject(SESSION_STORAGE) private storage: StorageService, private AuditTrailService: AuditTrailService) { }
  rowOptions = {
    // set background colour on every row, this is probably bad, should be using CSS classes
    "row-fail": (params)=>{return !params.data.isValid;},
    "row-pass": (params)=>{return params.data.isValid;}
  }
  columnDefs = [
    { field: 'approve_match', sortable: true, filter: true, headerName: '', resizable: true, suppressSizeToFit: true, cellRenderer: this.checkseln.bind(this), checkboxSelection: true, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, maxWidth: 50},
    { field: 'source_label_s_field',sortable: true, filter: true,  headerName: 'Source Label(s)', resizable: true, suppressSizeToFit: true, editable: true, headerCheckboxSelection: false, headerCheckboxSelectionFilteredOnly: false, maxWidth: 180,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'part_gcas', sortable: true, filter: true, headerName: 'Part GCAS', suppressSizeToFit: true, resizable: true, minWidth:100,width:100},
    { field: 'part_type', sortable: true, filter: true,  headerName: 'Part Type', resizable: true, suppressSizeToFit: true, minWidth:100,width:120},
    { field: 'part_description', sortable: true, filter: true,  headerName: 'Part Description', resizable: true, suppressSizeToFit: true, minWidth:100,width:210},
    { field: 'incoming_method_id', sortable: true, filter: true,  headerName: 'ENOV Method ID', resizable: true, suppressSizeToFit: true, minWidth:100,width: 360},
    { field: 'incoming_reportable_parameter', sortable: true, filter: true,  headerName: 'ENOV Reportable Parameter', resizable: true, suppressSizeToFit: true, minWidth:100,width: 230},
    { field: 'enovia_tm_specifics', sortable: true, filter: true,  headerName: 'Enovia TM Specifies', resizable: true, suppressSizeToFit: true, minWidth:70, width: 200},
    { field: 'existing_method_id', sortable: true, filter: true,  headerName: 'NEXUS Method ID', resizable: true, suppressSizeToFit: true, editable: true, minWidth:100,width: 320,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'existing_reportable_parameter', sortable: true, filter: true,  headerName: 'NEXUS Reportable Parameter', resizable: true, suppressSizeToFit: true, editable: true, minWidth:100,width: 250,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'nexus_parameter_list_id', sortable: true, filter: true,  headerName: 'Nexus Parameter List ID', resizable: true, suppressSizeToFit: true, editable: true, minWidth:70, width: 200,
      cellRenderer: function(params:any) {
        return '<span><i class="material-symbols-outlined" style="font-size:16px;text-align: right">edit</i>' + params.value + '</span>'
      }},
    { field: 'method_gcas', sortable: true, filter: true,  headerName: 'Method GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_GCAS', sortable: true, filter: true,  headerName: 'Master GCAS', resizable: true, suppressSizeToFit: true},
    { field: 'MASTER_VERSION', sortable: true, filter: true,  headerName: 'Master Rev', resizable: true, suppressSizeToFit: true, minWidth:100,width: 160}
      ];

  ngOnInit(): void {
    this.savedErrResp=this.productservice.getMasterMatchError();
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else if((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===false)){
      this.res = this.productservice.getMMFrame();
      this.modifiedResp=this.storage.get(this.productservice.username)['match_store'];
      for (var _i = 0, products_1 = this.res; _i < products_1.length; _i++) {
        products_1[_i]['isValid']=true
        for (var _j = 0, errArr = this.savedErrResp.MatchingErrorIndexes; _j < errArr.length; _j++) {
          if(errArr[_j].existing_method_id ===products_1[_i].existing_method_id &&
            errArr[_j].existing_reportable_parameter === products_1[_i].existing_reportable_parameter){
            products_1[_i]['isValid']=false;
            this.modifiedResp[_i]=products_1[_i]
            break;
          }
        }
        this.modifiedResp[_i]=products_1[_i];
      }
    }
    else if((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username)) && (this.AuditTrailService.AuditFilter===true)){
      this.res = this.AuditTrailService.AuditValues;
    }
    else
    {
    // Retrieve test method data from backend through product service
    this.body.match_store = this.productservice.getMasterMatch();
    this.body.tm_frame=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_frame');
    this.body.master_match=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-master_match');
    this.body.tm_match_keys=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-tm_match_keys');
    this.body.new_arr_mastermatching=this.AuditTrailService.getFromLocalStorage(this.productservice.username+'-new_arr_mastermatching');

    this.productservice.postMethodMatch(this.body)
      .subscribe(
        data => {
          this.res = data;
          if (this.res['matchError']){
            this.errorDefault = this.res['matchError'];

            this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match']);

          }
          else {
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username,this.res);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_store', this.res.master_store);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-match_store', this.res.match_store);
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-master_match_ui', this.res.master_match_ui);
            this.modifiedResp=this.res.match_store;

            for (var _i = 0, products_1 = this.modifiedResp; _i < products_1.length; _i++) {
              products_1[_i]['isValid']=true
              if(this.savedErrResp !=undefined && this.savedErrResp.MatchingErrorIndexes!=undefined && this.savedErrResp.MatchingErrorIndexes.length!=0) {
                for (var _j = 0, errArr = this.savedErrResp.MatchingErrorIndexes; _j < errArr.length; _j++) {
                  if (errArr[_j].existing_method_id === products_1[_i].existing_method_id &&
                    errArr[_j].existing_reportable_parameter === products_1[_i].existing_reportable_parameter) {
                    products_1[_i]['isValid'] = false;
                    this.modifiedResp[_i] = products_1[_i]
                    break;
                  }
                }
              }
              this.modifiedResp[_i]=products_1[_i];
            }
          }

                },
                error => {

                  this.errMsg = error;
                }        )
              }

  }
  onGridReady = (params: any) => {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    if(this.storage.get(this.productservice.username+'-method_match_selection')==null){
      params.api.forEachLeafNode((Node: any) => {
        Node.setSelected(Node.data.approve_match == 'Y');
      })
    }
  }
  checkseln (params: any): any {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
    let selectedRows
    let storedRowIds
    let selectedRowsData=this.productservice.getMethodMatchSelection()

    if (selectedRowsData && selectedRowsData.mastermethodmatch!=null && selectedRowsData.mastermethodmatch.length!=0) {
      params.api.forEachLeafNode((Node: any) => {
        selectedRowsData.mastermethodmatch.forEach(item1 => {
          if (Node.id == item1.id) {
            Node.setDataValue('source_label_s_field', item1.sourceLabel)
            Node.setDataValue('existing_method_id', item1.existing_method_id)
            Node.setDataValue('existing_reportable_parameter', item1.existing_reportable_parameter)
            Node.setSelected(true);
          }
        })
      })
    }
  }

  getSelectedRows() {
    // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    // set selected product data, saving it in the service
    this.SelectedTM = selectedData;
    this.productservice.setMMFrame(this.SelectedTM);

    const selectionMap = new mastermethodmatchseletion();
    selectedNodes.forEach(obj => {
      const myMap = new mastermethodmatch();
      myMap.id=obj.id
      myMap.sourceLabel= obj.data.source_label_s_field;
      myMap.existing_method_id=obj.data.existing_method_id;
      myMap.existing_reportable_parameter=obj.data.existing_reportable_parameter;
      selectionMap.mastermethodmatch.push(myMap)
    });
    console.log(this.agGrid.api.getRenderedNodes());
    this.productservice.setMethodMatchSelection(selectionMap)

    //const selectedRowIds = selectedNodes.map(node => node.id);
    //this.AuditTrailService.storeOnLocalStorage(this.productservice.username+'-method_match_selection', JSON.stringify(selectedRowIds));
    // Navigate to new page
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
  }
  returnWelcome() {
    this.router.navigate(['home/enovia/prod-select/prod/master-frame/test-method/master-method-match']);
  }
}
