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
import {FpcComponent} from './fpc/fpc.component';
import {MaterialComponent} from './material/material.component';
import {HomeComponent} from './home/home.component';
import {HelpDeskComponent} from './help-desk/help-desk.component';
import {FpcTemplateSingleComponent} from './fpc-template-single/fpc-template-single.component';
import {MaterialTemplateSingleComponent} from './material-template-single/material-template-single.component';
import {FPCPreviousRunsComponent} from './previous-runs/fpc/previous-runs.component';
import {MaterialPreviousRunsComponent} from './previous-runs/material/previous-runs.component';
import {EnoviaPreviousRunsComponent} from './previous-runs/enovia/previous-runs.component';
import {DatasetTabsComponent} from './dataset/dataset-tabs/dataset-tabs.component';
import {RecentRunsComponent} from "./dataset/recent-runs/recent-runs/recent-runs.component";

const routes: Routes = [
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign/data-load', component: DataLoadComponent},
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review/model-assign', component: ModelAssignComponent },
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review/sme-review', component: SmeReviewComponent},
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match/master-sme-review', component: MasterSmeReviewComponent},
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match/method-match', component: MethodMatchComponent},
  {path: 'home/enovia/prod-select/prod/master-frame/test-method/master-method-match', component: MasterMethodMatchComponent},
  {path: 'home/enovia/prod-select/prod/master-frame/test-method', component: TestmethodSelectComponent},
  {path: 'home/enovia/prod-select/prod/master-frame', component: MasterFrameComponent},
  {path: 'home/enovia/prod-select/prod', component: ProductComponent},
  {path: 'home/enovia/prod-select', component: ProductSelectComponent},
  {path: 'home/enovia/cmtInput/summary', component: CmtOutputPageComponent},
  {path: 'home/enovia/cmtInput', component: CmtInputPageComponent},
  {path: 'home/enovia/audittable', component: AuditDataLoadComponent},
  {path: 'home/enovia', component: WelcomeDetailComponent},
  {path: 'home/enovia/previous-runs', component: EnoviaPreviousRunsComponent},
  {path: 'home/fpc', component: FpcComponent},
  {path: 'home/fpc/previous-runs', component: FPCPreviousRunsComponent},
  {path: 'home/fpc/fpc-template-single', component: FpcTemplateSingleComponent},
  {path: 'home/fpc/fpc-template-single/new-template', component: FpcTemplateSingleComponent},
  {path: 'home/fpc/fpc-template-single/completed-templates', component: FpcTemplateSingleComponent},
  {path: 'home/material', component: MaterialComponent},
  {path: 'home/material/previous-runs', component: MaterialPreviousRunsComponent},
  {path: 'home/material/material-template-single', component: MaterialTemplateSingleComponent},
  {path: 'home/material/material-template-single/new-template', component: MaterialTemplateSingleComponent},
  {path: 'home/material/material-template-single/completed-templates', component: MaterialTemplateSingleComponent},
  {path: 'home/dataset/upload', component: DatasetTabsComponent},
  {path: 'home/dataset/create', component: DatasetTabsComponent},
  {path: 'home/dataset/recent-runs', component: RecentRunsComponent},
  {path: 'home/help-desk', component: HelpDeskComponent},
  {path: 'home', component: HomeComponent},
  {path: '**', component: LoginPageComponent}
  ];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
})
export class AppRoutingModule { }
