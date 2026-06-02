import { Component, OnInit, Inject, NgModule } from '@angular/core';
import { ProductService } from '../services/product.service';
import { FormsModule, FormGroup, FormBuilder, Validators, ReactiveFormsModule } from '@angular/forms';
import { Routes, RouterModule, Router } from '@angular/router';
import {throwError} from 'rxjs';
import { AuditTrailService } from '../services/audit-trail.service';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import {DOCUMENT} from '@angular/common';
import { environment } from 'src/environments/environment';

@Component({
  selector: 'app-login-page',
  templateUrl: './login-page.component.html',
  styleUrls: ['./login-page.component.css']
})

/*@NgModule({
  imports: [
    FormsModule,
    ReactiveFormsModule
  ],
  declarations: []
  }
)*/
export class LoginPageComponent implements OnInit {
  public login: FormGroup;
  isButtonVisible = false;
  loading = false;
  errorMsg = '';
  errorDefault = '';
  res: any = [];
  loginForm: any = [];
  public user: any;
  public posts: any;
  public new_post: any;

  constructor(public productservice: ProductService, private router: Router, private formBuilder: FormBuilder, private AuditTrailService: AuditTrailService, @Inject(SESSION_STORAGE) private storage: StorageService ,@Inject(DOCUMENT) private document: Document) {
    console.log('Login page component');
    this.productservice.logout();
    this.login = this.formBuilder.group({
      username: [{value: '', disabled: false}, Validators.required],
      //password: [{value: '', disabled: false}, Validators.required]
    })
   }

  ngOnInit() {
  }

  login_1() {
    // this.productservice.login({'username': this.user.username, 'password': this.user.password});
    this.productservice.login(this.user);
    // console.log(data, "data")
    // if (this.productservice.token) {
    //   console.log("I am fine")
    // }
    // for (let key in data) {
    //   if (key = 'closed'){
    //     console.log(key,"key")
    //     this.router.navigate(['home'])
    //   }

    // }
    }


  refreshToken() {
    this.productservice.refreshToken();
  }

  logout() {
    this.productservice.logout();
  }
  goto() {
    this.router.navigate(['/home'])
  }

  getPosts() {
    this.productservice.list().subscribe(
      // the first argument is a function which runs on success
      data => {
        this.posts = data;
        // convert the dates to a nice format
        for (let post of this.posts) {
          post.date = new Date(post.date);
        }
      },
      // the second argument is a function which runs on error
      err => console.error(err),
      // the third argument is a function which runs on completion
      () => console.log('done loading posts')
    );
  }

  createPost() {
    this.productservice.create(this.new_post, this.user.token).subscribe(
       data => {
         // refresh the list
         this.getPosts();
         return true;
       },
       error => {
         console.error('Error saving!');
         return throwError(error);
       }
    );
  }
  onSubmit() {
    this.errorDefault = '';
    this.res = this.login.value
    // console.log(this.res)
    this.login.disable();
    this.loading = true;
    if(environment.skipSSO){
      console.log("skipping SSO")
      this.document.location.href = '/home';
      this.AuditTrailService.storeOnLocalStorage('samltoken','123');
      this.productservice.username='TestUser';
      this.productservice.token = this.productservice.username;
      this.AuditTrailService.storeOnLocalStorage("userid", 'TestUser');
      return;
    }
    this.productservice.postLogin(this.res)
      .subscribe(
        data => {
          this.loginForm = data;
          this.AuditTrailService.clearStorage();
          // console.log(this.loginForm)
          if (this.loginForm == null){
            this.errorDefault = 'All Data already exists in the target system';
            this.loading = false;
            this.login.enable();
            this.login.reset();
            this.productservice.username = null;
            this.router.navigate(['/']);

          }
          // else if(data.statusText == 'Invalid Change required ID'){
          //   this.errorDefault = 'Invalid Change Request ID';
          //   this.loading = false;
          //   this.login.enable();
          //   this.login.reset();
          //   this.router.navigate(['/home/prod-select']);
          // }
          else {
          this.loading = false;
          this.productservice.username = this.loginForm['user'];
          this.productservice.token = this.productservice.username;
          this.productservice.setProductFrame(this.loginForm);
          console.log("url top test")
          this.AuditTrailService.storeOnLocalStorage("userid", this.loginForm['user']);
            if(environment.skipSSO){
              console.log("skipping SSO")
              this.document.location.href = '/home';
              this.AuditTrailService.storeOnLocalStorage('samltoken','123');
              this.productservice.username='TestUser';
              this.productservice.token = this.productservice.username;
              this.AuditTrailService.storeOnLocalStorage("userid", 'TestUser');
              return;
            }
            if(this.loginForm['skip_sso'] === true){
              console.log("skipping SSO for robot user");
              this.AuditTrailService.storeOnLocalStorage('samltoken', this.loginForm['user']);
              this.document.location.href = '/home';
              return;
            }
          this.document.location.href = environment.redirectUrl;
          //this.router.navigate(['/home']);
          //this.router.navigate(['https://fedauthtst.pg.com/idp/startSSO.ping?PartnerSpId=FPDLA']);
        }},
        error => {
        if (error.error instanceof ErrorEvent) {
          this.errorMsg = `Error: ${error.error.message}`;
          this.loading = false;
          this.login.enable();
          this.login.reset();
          this.productservice.username = null;
          console.log(this.errorMsg);
        } else {
            this.errorMsg = `Error: ${error.message}`;
            this.errorDefault = 'Invalid User';
            this.loading = false;
            this.login.enable();
            this.login.reset();
            this.productservice.username = null;
            console.log(this.errorMsg);
      }});
  }
    returnWelcome() {
      this.router.navigate(['/']);
    }
}
