import { NgModule } from '@angular/core';
import { Routes, RouterModule } from '@angular/router';
import { from } from 'rxjs';
import { ProductSelectComponent } from './product-select/product-select.component';
import { ProductComponent } from './product/product.component';
import { WelcomeDetailComponent } from './welcome-detail/welcome-detail.component';
import { DataLoadComponent } from './data-load/data-load.component';
import { TestmethodSelectComponent } from './testmethod-select/testmethod-select.component';
import { MethodMatchComponent } from './method-match/method-match.component';
import { ModelAssignComponent } from './model-assign/model-assign.component';
import { SmeReviewComponent } from './sme-review/sme-review.component';
import { LoginPageComponent } from './login-page/login-page.component';
import { CmtInputPageComponent } from './cmt-input-page/cmt-input-page.component';
import { CmtOutputPageComponent } from './cmt-output-page/cmt-output-page.component';
import { AuditDataLoadComponent } from './audit-data-load/audit-data-load.component';
import { MasterFrameComponent } from './master-frame/master-frame.component';
import { MasterMethodMatchComponent } from './master-method-match/master-method-match.component';
import { MasterSmeReviewComponent } from './master-sme-review/master-sme-review.component';

const routes: Routes = [
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load', component: DataLoadComponent},
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign', component: ModelAssignComponent },
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review', component: SmeReviewComponent},
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review', component: MasterSmeReviewComponent},
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match/method-match', component: MethodMatchComponent},
  {path: 'home/prod-select/prod/master-frame/test-method/master-method-match', component: MasterMethodMatchComponent},
  {path: 'home/prod-select/prod/master-frame/test-method', component: TestmethodSelectComponent},
  {path: 'home/prod-select/prod/master-frame', component: MasterFrameComponent},
  {path: 'home/prod-select/prod', component: ProductComponent},
  {path: 'home/prod-select', component: ProductSelectComponent},
  {path: 'home/cmtInput/summary', component: CmtOutputPageComponent},
  {path: 'home/cmtInput', component: CmtInputPageComponent},
  {path: 'home/audittable', component: AuditDataLoadComponent},
  {path: 'home', component: WelcomeDetailComponent},
  {path: '**', component: LoginPageComponent}
  ];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
})
export class AppRoutingModule { }
