import {Component, OnInit, Injectable, Inject, APP_ID, ViewChild, AfterViewInit} from '@angular/core';
import {ParamMap, Router, ActivatedRoute} from '@angular/router';
import {environment} from '../../../environments/environment';
import {SESSION_STORAGE, StorageService} from 'ngx-webstorage-service';
import {AuditTrailService} from '../../services/audit-trail.service';
import {ProductService} from '../../services/product.service';
import {MatTableDataSource} from '@angular/material/table';
import {previousRuns} from '../../model/body';
import PreviousRunsJson from './mock-previous-runs.json';
import {MatSort, Sort, MatSortModule} from '@angular/material/sort';
import {LiveAnnouncer} from '@angular/cdk/a11y';
import {MatProgressSpinnerModule} from '@angular/material/progress-spinner';
import {MatInputModule} from '@angular/material/input';

interface IProgressBar {
  progress: number;
}
@Component({
  selector: 'app-fpc-previous-runs',
  templateUrl: './previous-runs.component.html',
  styleUrl: './previous-runs.component.css'
})
export class MaterialPreviousRunsComponent implements AfterViewInit{
  progressBars: IProgressBar = {progress: 0};

  loading: boolean = false;
  res : any = [];
  body : any = [];
  items: any = [];
  username: any = '';
  showAll: any;
  filterValue: any;
  displayedColumns: string[] = ['title', 'product_id', 'enovia_product_revision', 'change_request', 'created', 'status', 'details'];
  //public dataSource = new MatTableDataSource(PreviousRunsJson);
  public dataSource = new MatTableDataSource<previousRuns>();

  @ViewChild(MatSort, { static: true }) sort: MatSort;

  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService,private route: ActivatedRoute, private _liveAnnouncer: LiveAnnouncer) {}

  ngAfterViewInit(): void {
    setInterval(() => this.addProgressBar(), 3000);

    // dynamic updating progress
    setTimeout(() => {
      this.updateProgressBar(this.progressBars, this.progressBars.progress + 25);
    }, 1000);

    if (!this.productservice.token) {
      this.productservice.logout()
      this.router.navigate(['/'])
    }
    console.log("PreviousRunsComponent details ---"+this.storage.get('userid'))
    this.username=this.storage.get('userid');
    this.body="{ \"shortname\": \""+this.route.snapshot.queryParamMap.get('shortname')+"\", \"userid\": \""+this.storage.get('userid')+"\"}";
    //this.AuditTrailService.storeOnLocalStorage('userid',this.username);
    this.loading = true;
    if(environment.skipSSO){
      this.AuditTrailService.storeOnLocalStorage('samltoken','saml_response');
      this.productservice.username='TestUser';
      this.productservice.token = 'TestUser';
      this.AuditTrailService.storeOnLocalStorage('username',this.productservice.username);
      //the code below
      setTimeout(() => {
        this.updateProgressBar(this.progressBars, this.progressBars.progress + 25);
      }, 1000);
      this.productservice.fetchMaterialPreviousRuns().subscribe(
        data => {
          setTimeout(() => {
            this.updateProgressBar(this.progressBars, this.progressBars.progress + 50);
          }, 1000);
            this.items = data;
            this.dataSource = new MatTableDataSource(this.items);
            this.dataSource.sort = this.sort;

            //filter
            let aDate = new Date();
            aDate.setDate(aDate.getDate() - 7);
            this.dataSource.data =
              this.dataSource.data.filter(e=> new Date(e.created) >= aDate && new Date(e.created) <= new Date());
            setTimeout(() => {
              this.updateProgressBar(this.progressBars, this.progressBars.progress + 100);
            }, 1000);
            this.loading = false;
        });
      //to be moved inside the following block
      return;
    }

    if(!this.productservice.username){
      //get saml token from backend api
      this.productservice.getsamlresponseapi(this.body)
        .subscribe(
          data => {
            this.res = data;
            console.log('saml fetch success');
            this.AuditTrailService.storeOnLocalStorage('samltoken',this.res.saml_response);
            this.productservice.username=this.username;
            this.productservice.token = this.productservice.username;

            this.productservice.fetchMaterialPreviousRuns().subscribe(
              data => {
                  this.items = data;
                  this.dataSource = new MatTableDataSource(this.items);
                  this.dataSource.sort = this.sort;

                  let aDate = new Date();
                  aDate.setDate(aDate.getDate() - 7);
                  this.dataSource.data =
                    this.dataSource.data.filter(e=> new Date(e.created) >= aDate && new Date(e.created) <= new Date());
                  this.loading = false;
                });
          },
          error => {
            console.log('error in fetching token');
            this.productservice.logout();
            this.router.navigate(['/']);
          });
    } else {
        this.loading=true;
        this.productservice.fetchMaterialPreviousRuns().subscribe(
          data => {
            this.items = data;
            this.dataSource = new MatTableDataSource(this.items);
            this.dataSource.sort = this.sort;

            let aDate = new Date();
            aDate.setDate(aDate.getDate() - 7);
            this.dataSource.data =
              this.dataSource.data.filter(e=> new Date(e.created) >= aDate && new Date(e.created) <= new Date());
            this.loading=false;
          });
    }

    /*this.loginForm=this.AuditTrailService.getFromLocalStorage('userid');
    if (this.loginForm){
     this.productservice.username=this.loginForm['user']
    }*/
  }
  public getAllOwners = () => {
    /*this.repoService.getData('api/owner')
      .subscribe(res => {
        this.dataSource.data = res as PreviousRuns[];
      })*/
  }
  public redirectToDetails = (id: string) => {

  }
  public redirectToUpdate = (id: string) => {

  }
  public redirectToDelete = (id: string) => {

  }
  applyFilter(filterValue: any) {
      filterValue = filterValue.target.value.trim(); // Remove whitespace
      filterValue = filterValue.toLowerCase(); // MatTableDataSource defaults to lowercase matches
      this.dataSource.filter = filterValue;
      this.filterValue = filterValue;
  }
  refreshData(){
    this.loading=true;
    this.dataSource.data = [];
    setTimeout(() => {
      this.updateProgressBar(this.progressBars, this.progressBars.progress + 25);
    }, 500);
    this.productservice.fetchMaterialPreviousRuns().subscribe(
      data => {
        this.items = data;
        this.dataSource = new MatTableDataSource(this.items);
        this.dataSource.sort = this.sort;
        setTimeout(() => {
          this.updateProgressBar(this.progressBars, this.progressBars.progress + 50);
        }, 500);

        if(this.showAll) {
          let aDate = new Date();
          aDate.setDate(aDate.getDate() - 90);
          this.dataSource.data =this.items;
        } else {
          let aDate = new Date();
          aDate.setDate(aDate.getDate() - 7);
          this.dataSource.data =
            this.dataSource.data.filter(e => new Date(e.created) >= aDate && new Date(e.created) <= new Date());
        }
        this.dataSource.filter = this.filterValue;
        setTimeout(() => {
          this.updateProgressBar(this.progressBars, this.progressBars.progress + 100);
        }, 500);
        this.loading = false;
      });
  }
  toggleControl(event: { target: { checked: any; }; }) {
    // variable passed into view variable (load_boolean)
    this.showAll = !this.showAll;
    this.loading = true;
    if(this.showAll) {
      let aDate = new Date();
      aDate.setDate(aDate.getDate() - 90);
      this.dataSource.data =this.items;
    } else {
      let aDate = new Date();
      aDate.setDate(aDate.getDate() - 7);
      this.dataSource.data =
        this.dataSource.data.filter(e => new Date(e.created) >= aDate && new Date(e.created) <= new Date());
    }
    this.dataSource.filter = this.filterValue;
    this.loading = false;
  }
  announceSortChange(sortState: Sort) {
    if (sortState.direction) {
      this._liveAnnouncer.announce(`Sorted ${sortState.direction}ending`);
    } else {
      this._liveAnnouncer.announce('Sorting cleared');
    }
  }
  addProgressBar() {
    this.progressBars={ progress: 0 };
  }

  updateProgressBar(progressBar: IProgressBar, value: number) {
      progressBar.progress = value;
  }
}
