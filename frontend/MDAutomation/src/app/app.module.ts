import { BrowserModule } from '@angular/platform-browser';
import { NgModule } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AppRoutingModule } from './app-routing.module';
import { RouterModule } from '@angular/router';
import { AppComponent } from './app.component';
import { ProductComponent } from './product/product.component';
import { HttpClientModule } from '@angular/common/http';
import { ReactiveFormsModule } from '@angular/forms';
import { ProductSelectComponent } from './product-select/product-select.component';
import { WelcomeDetailComponent } from './welcome-detail/welcome-detail.component';
import { AgGridModule } from 'ag-grid-angular';
import { DataLoadComponent } from './data-load/data-load.component';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
import { TestmethodSelectComponent } from './testmethod-select/testmethod-select.component';
import { MethodMatchComponent } from './method-match/method-match.component';
import { ModelAssignComponent } from './model-assign/model-assign.component';
import { SmeReviewComponent } from './sme-review/sme-review.component';
import { LoginPageComponent } from './login-page/login-page.component';
import { ProductService } from './services/product.service';
import { CmtInputPageComponent } from './cmt-input-page/cmt-input-page.component';
import { CmtOutputPageComponent } from './cmt-output-page/cmt-output-page.component';
import { AuditDataLoadComponent } from './audit-data-load/audit-data-load.component';
import { StorageServiceModule} from 'ngx-webstorage-service';
import { MasterFrameComponent } from './master-frame/master-frame.component';
import { MasterMethodMatchComponent } from './master-method-match/master-method-match.component';
import { MasterSmeReviewComponent } from './master-sme-review/master-sme-review.component';
import { MatSelectModule } from '@angular/material/select';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';

@NgModule({
  declarations: [
    AppComponent,
    ProductComponent,
    ProductSelectComponent,
    WelcomeDetailComponent,
    DataLoadComponent,
    TestmethodSelectComponent,
    MethodMatchComponent,
    ModelAssignComponent,
    SmeReviewComponent,
    LoginPageComponent,
    CmtInputPageComponent,
    CmtOutputPageComponent,
    AuditDataLoadComponent,
    MasterFrameComponent,
    MasterMethodMatchComponent,
    MasterSmeReviewComponent
  ],
  imports: [
    BrowserModule,
    AppRoutingModule,
    HttpClientModule,
    ReactiveFormsModule,
    FormsModule,
    AgGridModule,
    BrowserAnimationsModule,
    StorageServiceModule,
    MatSelectModule,
    RouterModule,
    MatInputModule,
    MatIconModule
  ],
  providers: [ProductService],
  bootstrap: [AppComponent]
})
export class AppModule { }
