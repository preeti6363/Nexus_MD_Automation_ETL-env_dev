import { Component, OnInit } from '@angular/core';
import { Routes, RouterModule, Router } from '@angular/router';
import { ProductService } from '../services/product.service';

@Component({
  selector: 'app-data-load',
  templateUrl: './data-load.component.html',
  styleUrls: ['./data-load.component.css']
})
export class DataLoadComponent implements OnInit {
  SelectedProd: any = [];
  res: any = [];
  loadApproval: any = false;
  loading: any = false;
  loadSuccess: any = false;
  MsgToDisplay = '';
  errorMsg = '';
  constructor(private productservice: ProductService, private router: Router) { }

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
  }

  beginTransformLoad() {
      console.log('begin Transform Load');
      console.log(this.productservice.res);
      // disable "begin" button
      this.loading = true;
      this.MsgToDisplay = '';
      // console.log(this.productservice.getMAFrame())
      // recall the selected product data
      this.SelectedProd = this.productservice.getMAFrame();
      // this.loadApproval = true;
      // include load request as part of this response
      this.SelectedProd.push(this.loadApproval);
      // submit api request to finish transformation and begin load
      this.productservice.postTMSelected(this.SelectedProd).subscribe((data) => {
        this.res = data;
        this.loadSuccess = true;
        if ((this.loadApproval) && !(this.res['Error_Unit_Suppler']) && !(this.res['Error_Supplier']) && !(this.res['Error_Unit'])) {
          this.MsgToDisplay = 'Load Successful';
        }
        else if (this.res['Error_Unit_Suppler']){
          this.MsgToDisplay = this.res['Error_Unit_Suppler'];
          this.loading = false;
        }
        else if (this.res['Error_Supplier']){
          this.MsgToDisplay = this.res['Error_Supplier'];
          this.loading = false;
        }
        else if (this.res['Error_Unit']){
          this.MsgToDisplay = this.res['Error_Unit'];
          this.loading = false;
        }
        else {
          this.MsgToDisplay = 'Transformation Successful';
        }
        this.loading = false;
        this.SelectedProd.pop();
      },
      error => {
        this.loading = false;
        if (error.error instanceof ErrorEvent) {
          this.errorMsg = `Error: ${error.error.message}`;
          this.MsgToDisplay = 'Load Failed';
      } else {
          this.errorMsg = `Error: ${error.message}`;
          this.MsgToDisplay = 'Load Failed';
        }
      });
  }

  toggleLoad(event: { target: { checked: any; }; }) {
      // variable passed into view variable (load_boolean)
      this.loadApproval = !this.loadApproval;
  }

  returnWelcome() {
    this.router.navigate(['/home']);
  }

}
