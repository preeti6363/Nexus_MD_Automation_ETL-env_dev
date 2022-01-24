import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AuditTrailService } from '../services/audit-trail.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { LOCAL_STORAGE, StorageService } from 'ngx-webstorage-service';
import { elementEventFullName } from '@angular/compiler/src/view_compiler/view_compiler';

@Component({
  selector: 'app-audit-data-load',
  templateUrl: './audit-data-load.component.html',
  styleUrls: ['./audit-data-load.component.css']
})
export class AuditDataLoadComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  result: any = [];
  body: any = [];
  temp: any = '';
  SelectedAudit: any = [];
  output: any = [];
  msgOutput: any = '';
  
  constructor(private AuditTrailService: AuditTrailService, private router: Router, private productservice: ProductService, @Inject(LOCAL_STORAGE) private storage: StorageService) { }
  columnDefs = [
    // { field: '', headerName: 'UrlLink', resizable: true, suppressSizeToFit: false, cellRenderer = this.fetchNextpage()},
    { field: 'dataload_id', cellRenderer: this.createHyperLink.bind(this), sortable: true, filter: true,  headerName: 'DataLoad ID', resizable: true, suppressSizeToFit: false, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, checkboxSelection: true},
    { field: 'dataload_type', sortable: true, filter: true,  headerName: 'DataLoad Type', resizable: true, suppressSizeToFit: false},
    { field: 'dataload_status', sortable: true, filter: true,  headerName: 'DataLoad Status', resizable: true, suppressSizeToFit: false},
    { field: 'dataload_desc', editable: true, sortable: true, filter: true,  headerName: 'Dataload Desc', resizable: true, suppressSizeToFit: false},
    { field: 'changerequestid', sortable: true, filter: true,  headerName: 'Change RequestId', resizable: true, suppressSizeToFit: false},
    { field: 'longdescription', sortable: true, filter: true,  headerName: 'Long Description', resizable: true, suppressSizeToFit: false},
    { field: 'department', sortable: true, filter: true,  headerName: 'Department', resizable: true, suppressSizeToFit: false},
    { field: 'createby', sortable: true, filter: true,  headerName: 'CreateBy', resizable: true, suppressSizeToFit: false},
    { field: 'createdt', sortable: true, filter: true,  headerName: 'CreateDt', resizable: true, suppressSizeToFit: false}
  ];

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else 
    {
    // Retrieve data load from backend through Audit trail service
    
    // console.log(this.AuditTrailService.getDataLoad())
    this.AuditTrailService.AuditFilter = true
    this.AuditTrailService.getDataLoad()
      .subscribe(
        data => {
          // console.log(data)
          this.res = data;
                },)
              }
    
  }

  createHyperLink(params: any): any {
    if (!params.data) { return; }
    const spanElement = document.createElement('span');
    spanElement.innerHTML = `<a href="${this.homeUrl}" > ${params.value} </a> `;
    spanElement.addEventListener('click', ($event) => {
      $event.preventDefault();
      // The below code is used to navigate from one page to another page in angular. you can change it          // according to your requirement.
      if((this.storage.get(this.productservice.username)) && ('products' in this.storage.get(this.productservice.username))) {
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.products.filter((x: { dataload_id: any; }) => x.dataload_id=== params.value);
        let indArr: {[key: string]: any} = { 'products':this.result}
        this.AuditTrailService.AuditValues = indArr;
        this.router.navigate(['/home/prod-select/prod']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('testMethods' in this.storage.get(this.productservice.username))) {
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.testMethods.filter((x: { dataload_id: any; }) => x.dataload_id=== params.value)
        let indArr: {[key: string]: any} = { 'testMethods':this.result}
        this.AuditTrailService.AuditValues = indArr
        this.router.navigate(['/home/prod-select/prod/master-frame/test-method']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('match_store' in this.storage.get(this.productservice.username))) {
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.match_store.filter((x: { dataload_id: any; }) => x.dataload_id=== params.value);
        let indArr: {[key: string]: any} = { 'match_store':this.result}
        this.AuditTrailService.AuditValues = indArr;
        this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('model_frame' in this.storage.get(this.productservice.username))) {
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.model_frame.filter((x: { dataload_id: any; }) => x.dataload_id=== params.value);
        let indArr: {[key: string]: any} = { 'model_frame':this.result}
        this.AuditTrailService.AuditValues = indArr;
        this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('review_frame' in this.storage.get(this.productservice.username))) {
        // console.log(this.storage.get(this.productservice.username));
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.review_frame.filter((x: { dataload_id: any; }) => x.dataload_id=== params.value);
        let indArr: {[key: string]: any} = { 'review_frame':this.result}
        this.AuditTrailService.AuditValues = indArr;
        
        this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('master_review' in this.storage.get(this.productservice.username))) {
        // console.log(this.storage.get(this.productservice.username));
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.master_review.filter((x: { dataload_id_y: any; }) => x.dataload_id_y=== params.value);
        let indArr: {[key: string]: any} = { 'master_review':this.result}
        this.AuditTrailService.AuditValues = indArr;
        
        this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('master_frame' in this.storage.get(this.productservice.username))) {
        // console.log(this.storage.get(this.productservice.username));
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.master_frame.filter((x: { dataload_id_y: any; }) => x.dataload_id_y=== params.value);
        let indArr: {[key: string]: any} = { 'master_frame':this.result}
        this.AuditTrailService.AuditValues = indArr;
        
        this.router.navigate(['home/prod-select/prod/master-frame']);
      }
      else if ((this.storage.get(this.productservice.username)) && ('master_match' in this.storage.get(this.productservice.username))) {
        // console.log(this.storage.get(this.productservice.username));
        this.res = this.storage.get(this.productservice.username);
        this.result = this.res.master_match.filter((x: { dataload_id_y: any; }) => x.dataload_id_y=== params.value);
        let indArr: {[key: string]: any} = { 'master_match':this.result}
        this.AuditTrailService.AuditValues = indArr;
        
        this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match']);
      }
      else {
        this.router.navigate(['/home/prod-select'])
      }
    });
    return spanElement;
  }

  get homeUrl(): string {
    return 'home/prod-select';
  }

  fetchNextpage(){
      // let keyData = params.data.key;
      // let newLink = 
      // `<a href= https://ag-grid.com/${keyData}-getting-started
      // target="_blank">${keyData}</a>`;
      let newLink = '<a href = https://nx-n.pg.com:8443/labvantage></a>'
      return newLink;
  }

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    // params.api.sizeColumnsToFit();
  }
  savedata(){
     // retrieve selected rows from UI grid
    const selectedNodes = this.agGrid.api.getSelectedNodes();
    const selectedData = selectedNodes.map(node => node.data );
    console.log(selectedData)
    this.SelectedAudit = selectedData
    console.log(this.SelectedAudit)
  //   // set selected data, saving it in the service
    this.AuditTrailService.postSaveData(this.SelectedAudit)
    .subscribe(
      data => {
        this.output = data;
        if (this.output['dataload']){
          this.msgOutput = 'Saved Successfully'
        }
        // this.AuditTrailService.storeOnLocalStorage(this.productservice.username, this.res);
              },
    )
  }

  // getSelectedRows() {
  //   // retrieve selected rows from UI grid
  //   const selectedNodes = this.agGrid.api.getSelectedNodes();
  //   const selectedData = selectedNodes.map(node => node.data );
  //   // set selected product data, saving it in the service
  //   this.SelectedTM = selectedData;
  //   this.ProductService.setMMFrame(this.SelectedTM);
  //   // Navigate to new page
  //   this.router.navigate(['home/prod-select/prod/test-method/method-match/model-assign']);
  // }
  returnWelcome() {
    this.router.navigate(['home']);
  }

}

