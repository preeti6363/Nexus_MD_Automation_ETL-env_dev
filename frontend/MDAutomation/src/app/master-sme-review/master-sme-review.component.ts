import { Component, OnInit, ViewChild, Inject } from '@angular/core';
import { ProductService } from '../services/product.service';
import { AgGridAngular } from 'ag-grid-angular';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';
import { LOCAL_STORAGE, StorageService } from 'ngx-webstorage-service';

@Component({
  selector: 'app-master-sme-review',
  templateUrl: './master-sme-review.component.html',
  styleUrls: ['./master-sme-review.component.css']
})
export class MasterSmeReviewComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];
  SelectedRev: any = [];
  errMsg: any = '';

  constructor(private productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(LOCAL_STORAGE) private storage: StorageService) { }
  columnDefs = [
    { field: 'TestMethodID', sortable: true, filter: true,  headerName: 'Test Method ID', resizable: true, suppressSizeToFit: false, headerCheckboxSelection: true, headerCheckboxSelectionFilteredOnly: true, checkboxSelection: true},
    { field: 'TestMethodDesc', sortable: true, filter: true,  headerName: 'Test Method Desc', resizable: true, suppressSizeToFit: false },
    // { field: 'tm_gcas', sortable: true, filter: true,  headerName: 'TM GCAS', resizable: true, suppressSizeToFit: false },
    { field: 'GeneratedTMID', sortable: true, filter: true,  headerName: 'Existing Method ID', resizable: true, suppressSizeToFit: false, editable: true},
    { field: 'SuggestedParameter', editable: true , sortable: true, filter: true,  headerName: 'Existing Reportable Parameter', resizable: true, suppressSizeToFit: false },
    { field: 'RefKey', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Number', resizable: true, suppressSizeToFit: false},
    { field: 'Refsys', editable: true ,sortable: true, filter: true,  headerName: 'Procedure Source', resizable: true, suppressSizeToFit: false},
    { field: 'MASTER_VERSION', editable: true ,sortable: true, filter: true,  headerName: 'MASTER VERSION', resizable: true, suppressSizeToFit: false},
    { field: 'MASTER_GCAS', editable: true ,sortable: true, filter: true,  headerName: 'MASTER GCAS', resizable: true, suppressSizeToFit: false}
    
  ];

  ngOnInit(): void {
    // Check authentication
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    else if ((this.storage.get(this.productservice.username)) && ('master-review' in this.storage.get(this.productservice.username))  && (this.AuditTrailService.AuditFilter===false)){
      console.log(this.storage.get(this.productservice.username))
      this.res = this.storage.get(this.productservice.username);
      // this.productservice.postTestMethod(this.res)
    }
    else 
    {
    // Retrieve test method data from backend through product service
    this.body = this.productservice.getMMFrame()
    console.log(this.body,"tm comp")
    this.productservice.postMasterReview(this.body)
      .subscribe(
        data => {
          this.res = data;
          
          if (this.res['MatchingError']){
            this.errMsg = this.res['MatchingError'];
            // this.router.navigate(['home/prod-select']);
          }
          else {
            this.AuditTrailService.storeOnLocalStorage(this.productservice.username, this.res);
          }
                },
                error => {
                  this.errMsg = `Error: ${error.error.message}`;;
                  }        
      )
              }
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
    console.log(selectedNodes)
    // const selectedData = selectedNodes;
    // set selected product data, saving it in the service
    this.SelectedRev = selectedData;
    console.log(this.SelectedRev)
    this.productservice.setMasterReview(this.SelectedRev);
    // Navigate to new page
    this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review']);
  }
  returnWelcome() {
    this.router.navigate(['home/prod-select/prod/master-frame/test-method/master-method-match/method-match']);
  }

}
