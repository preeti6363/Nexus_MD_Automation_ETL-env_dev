import { Component, OnInit, ViewChild } from '@angular/core';
import { CmtCheckerService } from '../services/cmt-checker.service';
import { Router } from '@angular/router';
import { AgGridAngular } from 'ag-grid-angular';
import { ProductService } from '../services/product.service';

@Component({
  selector: 'app-cmt-output-page',
  templateUrl: './cmt-output-page.component.html',
  styleUrls: ['./cmt-output-page.component.css']
})
export class CmtOutputPageComponent implements OnInit {
  @ViewChild('agGrid')
  agGrid!: AgGridAngular;
  res: any = [];
  body: any = [];

  constructor(private CmtCheckerService: CmtCheckerService, private router: Router, private productservice: ProductService ) { }
    // Column properties for Ag-Grid
    columnDefs = [
      // { field: 'index', sortable: true, filter: true, headerName: 'Index',  resizable: true, suppressSizeToFit: true, sort: 'asc', headerCheckboxSelection: false, headerCheckboxSelectionFilteredOnly: false},
      { field: 'Tab', sortable: true, filter: true, headerName: 'Tab', resizable: true, suppressSizeToFit: true },
      { field: 'Check', sortable: true, filter: true, headerName: 'Check', resizable: true, suppressSizeToFit: true },
      { field: 'Actions_Needed', sortable: true, filter: true, headerName: 'Actions_Needed', resizable: true, suppressSizeToFit: true },
      { field: 'count', sortable: true, filter: true, headerName: 'Count', resizable: true, suppressSizeToFit: true },
    ];

  ngOnInit(): void {
    // if (!this.productservice.token) {
    //   this.productservice.logout()
    //   this.router.navigate(['/'])
    // }
    // else
    {
    this.res = this.CmtCheckerService.getSummaryFrame();
  }
  }

  onGridReady(params: { api: { sizeColumnsToFit: () => void; }; }) {
    // actions that complete upon creation of the grid
    // Autosize columns to the screen size
    params.api.sizeColumnsToFit();
  }

  returnWelcome() {
    this.router.navigate(['home/cmtInput']);
  }

}
