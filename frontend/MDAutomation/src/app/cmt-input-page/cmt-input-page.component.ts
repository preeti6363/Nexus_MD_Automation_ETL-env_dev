import { Component, OnInit } from '@angular/core';
import { Routes, RouterModule, Router } from '@angular/router';
import { FormControl, FormGroup, FormBuilder, Validators, FormArray, ReactiveFormsModule } from '@angular/forms';
import { CmtCheckerService } from '../services/cmt-checker.service';
import { ProductService } from '../services/product.service';

@Component({
  selector: 'app-cmt-input-page',
  templateUrl: './cmt-input-page.component.html',
  styleUrls: ['./cmt-input-page.component.css']
})
export class CmtInputPageComponent implements OnInit {
  public CmtDetails: FormGroup;
  res: any = [];
  errorMsg = '';
  errorDefault = '';
  loading = false;
  summary: any = [];
  dqApproval: any = false;
  constructor(private router: Router, private productservice: ProductService,private cmtService: CmtCheckerService, private formBuilder: FormBuilder) {
    this.CmtDetails = this.formBuilder.group({
      ChangeRequest: [{value: '', disabled: false}, Validators.required],
      dqValue: this.dqApproval
    });
   }

  ngOnInit(): void {
    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
  }

  onSubmit() {
    this.errorDefault = '';
    // set Data quality check value
    this.CmtDetails.controls['dqValue'].setValue(this.dqApproval);
    this.res = this.CmtDetails.value
    this.CmtDetails.disable();
    this.loading = true;
    this.cmtService.posCmt(this.res)
      .subscribe(
        data => {
          this.summary = data;
          console.log(this.summary)
          if (this.summary == null){
            this.errorDefault = 'Invalid Change Request';
            this.loading = false;
            this.CmtDetails.enable();
            // this.CmtDetails.reset();
            this.router.navigate(['home/cmtInput']);
          } 
          else if (this.summary == 'notFound'){
            this.errorDefault = this.summary['notFound'];
            this.loading = false;
            this.CmtDetails.enable();
            // this.CmtDetails.reset();
            this.router.navigate(['home/cmtInput']);
          }
          else {
          this.loading = false;
          this.cmtService.setSummaryFrame(this.summary);
          this.router.navigate(['home/cmtInput/summary']);
        }},
        error => {
        if (error.error instanceof ErrorEvent) {
          this.errorMsg = `Error: ${error.error.message}`;
          this.loading = false;
          this.CmtDetails.enable();
          // this.CmtDetails.reset();
          console.log(this.errorMsg);
        } else {
            this.errorMsg = `Error: ${error.message}`;
            this.errorDefault = 'Please check the Nexus SharePoint for output. Contact the support team if no output present.';
            this.loading = false;
            this.CmtDetails.enable();
            // this.CmtDetails.reset();
            console.log(this.errorMsg);
      }});
  }
    returnWelcome() {
      this.router.navigate(['home']);
    }

    toggleLoad(event: { target: { checked: any; }; }) {
      // variable passed into view variable (load_boolean)
      this.dqApproval = !this.dqApproval;
  }

}
