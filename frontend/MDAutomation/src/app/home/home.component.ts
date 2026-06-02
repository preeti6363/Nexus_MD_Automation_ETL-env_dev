import {Component, Inject, OnInit, ViewChild, ViewEncapsulation} from '@angular/core';
import {SESSION_STORAGE, StorageService} from 'ngx-webstorage-service';
import {MatTableDataSource} from '@angular/material/table';
import {previousRuns} from '../model/body';
import {MatSort, Sort} from '@angular/material/sort';
import {ProductService} from '../services/product.service';
import {ActivatedRoute, Router} from '@angular/router';
import {LiveAnnouncer} from '@angular/cdk/a11y';
import {AuditTrailService} from '../services/audit-trail.service';
import {environment} from '../../environments/environment';
import {ErrorDialog} from '../material-template-single/material-template-single.component';

@Component({
  selector: 'home',
  templateUrl: './home.component.html',
  styleUrl: './home.component.css',
  encapsulation: ViewEncapsulation.None
})
export class HomeComponent implements OnInit {
  loading: boolean = false;
  res : any = [];
  body : any = [];
  items: any = [];
  username: any = '';
  showAll: any;
  displayedColumns: string[] = ['title', 'new_fpp_gcas', 'new_fpp_revision', 'is_new_fpp_in_controlled_release', 'created', 'status', 'details'];
  //public dataSource = new MatTableDataSource(PreviousRunsJson);
  public dataSource = new MatTableDataSource<previousRuns>();

  @ViewChild(MatSort, { static: true }) sort: MatSort;

  constructor(public productservice: ProductService, private router: Router, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService,private route: ActivatedRoute, private _liveAnnouncer: LiveAnnouncer) {
    this.username=storage.get('userid');
  }
  ngOnInit(): void {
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
      return;
    }

    // Robot users have samltoken set during login (no SAML flow), skip the API fetch
    if(this.storage.get('samltoken') && !this.route.snapshot.queryParamMap.get('shortname')){
      this.productservice.username = this.username;
      this.productservice.token = this.productservice.username;
      this.AuditTrailService.storeOnLocalStorage('username', this.username);
      this.loading = false;
      return;
    }

    if(!this.productservice.username){
      //get saml token from backend api
      this.productservice.getsamlresponseapi(this.body)
        .subscribe(
          data => {
            this.res = data;
            console.log('saml fetch success');
            this.AuditTrailService.storeOnLocalStorage('samltoken', this.res.saml_response);
            this.productservice.username = this.username;
            this.AuditTrailService.storeOnLocalStorage('username',this.username);
            this.productservice.token = this.productservice.username;
          }, error => {
            console.log(error);
            if (!this.productservice.token) {
              this.productservice.logout()
              this.router.navigate(['/'])
            }
          });
    } else {
      this.loading=true;
      if (!this.productservice.token) {
        this.productservice.logout()
        this.router.navigate(['/'])
      }
    }
    /*this.loginForm=this.AuditTrailService.getFromLocalStorage('userid');
    if (this.loginForm){
     this.productservice.username=this.loginForm['user']
    }*/
  }
}
