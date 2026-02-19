import {BrowserModule} from '@angular/platform-browser';
import {NgModule} from '@angular/core';
import {FormsModule, ReactiveFormsModule} from '@angular/forms';
import {AppRoutingModule} from './app-routing.module';
import {RouterModule} from '@angular/router';
import {AppComponent} from './app.component';
import {ProductComponent} from './product/product.component';
import {HttpClientModule} from '@angular/common/http';
import {ProductSelectComponent} from './product-select/product-select.component';
import {WelcomeDetailComponent} from './welcome-detail/welcome-detail.component';
import {AgGridModule} from 'ag-grid-angular';
import {DataLoadComponent} from './data-load/data-load.component';
import {BrowserAnimationsModule} from '@angular/platform-browser/animations';
import {TestmethodSelectComponent} from './testmethod-select/testmethod-select.component';
import {MethodMatchComponent} from './method-match/method-match.component';
import {ModelAssignComponent} from './model-assign/model-assign.component';
import {SmeReviewComponent} from './sme-review/sme-review.component';
import {LoginPageComponent} from './login-page/login-page.component';
import {ProductService} from './services/product.service';
import {CmtInputPageComponent} from './cmt-input-page/cmt-input-page.component';
import {CmtOutputPageComponent} from './cmt-output-page/cmt-output-page.component';
import {AuditDataLoadComponent} from './audit-data-load/audit-data-load.component';
import {StorageServiceModule} from 'ngx-webstorage-service';
import {MasterFrameComponent} from './master-frame/master-frame.component';
import {MasterMethodMatchComponent} from './master-method-match/master-method-match.component';
import {MasterSmeReviewComponent} from './master-sme-review/master-sme-review.component';
import {MatSelectModule} from '@angular/material/select';
import {MatMenuModule} from '@angular/material/menu';
import {MatButtonModule} from '@angular/material/button';
import {MatIconModule} from '@angular/material/icon';
import {MatCardModule} from '@angular/material/card';
import {MatTabsModule} from '@angular/material/tabs';
import {MatSidenavModule} from '@angular/material/sidenav';
import {MatToolbarModule} from '@angular/material/toolbar';
import {MatTooltipModule} from '@angular/material/tooltip';
import {MatInputModule} from '@angular/material/input';
import {MatTableModule} from '@angular/material/table';
import {MatPaginatorModule} from '@angular/material/paginator';
import {MatSortModule} from '@angular/material/sort';
import {MatProgressSpinnerModule} from '@angular/material/progress-spinner';
import {MatStepperModule} from '@angular/material/stepper';
import {MatCheckboxModule} from '@angular/material/checkbox';
import {DragDropModule} from '@angular/cdk/drag-drop';
import {MatRadioModule} from '@angular/material/radio';
import {MatSliderModule} from '@angular/material/slider';
import {MatDatepickerModule} from '@angular/material/datepicker';
import {MatNativeDateModule, MatRippleModule} from '@angular/material/core';
import {MatGridListModule} from '@angular/material/grid-list';
import {MatTreeModule} from '@angular/material/tree';
import {ScrollingModule} from '@angular/cdk/scrolling';
import {MatListModule} from '@angular/material/list';
import {MatDialogModule} from '@angular/material/dialog';
import {FpcComponent} from './fpc/fpc.component';
import {MaterialComponent} from './material/material.component';
import {HelpDeskComponent} from './help-desk/help-desk.component';
import {HomeComponent} from './home/home.component';
import {FpcTemplateSingleComponent} from './fpc-template-single/fpc-template-single.component';
import {DragDirective} from './services/drag.dropdown';
import {MaterialTemplateSingleComponent} from './material-template-single/material-template-single.component';
import {MAT_FORM_FIELD_DEFAULT_OPTIONS} from '@angular/material/form-field';
import {OnlyNumberDirective} from './services/only-number.directive';
import {DropdownModule} from 'primeng/dropdown';
import {InputTextModule} from 'primeng/inputtext';
import {FPCPreviousRunsComponent} from './previous-runs/fpc/previous-runs.component';
import {MaterialPreviousRunsComponent} from './previous-runs/material/previous-runs.component';
import {EnoviaPreviousRunsComponent} from './previous-runs/enovia/previous-runs.component';
import {MatProgressBarModule} from '@angular/material/progress-bar';
import {MatExpansionModule} from '@angular/material/expansion';
import {
  DatasetTabsComponent
} from './dataset/dataset-tabs/dataset-tabs.component';
import {CreateDatasetComponent} from "./dataset/create-dataset/create-dataset.component";
import {TabViewModule} from "primeng/tabview";
import {ToastComponent} from "./shared/toast/toast.component";
import {MessageService} from "primeng/api";
import {DatasetContainerComponent} from "./dataset/dataset-container/dataset-container.component";
import {DialogService} from 'primeng/dynamicdialog';
import {FpcValueSelectorComponent} from './shared/fpc-value-selector';
import {FpgcasListComponent} from './product-select/fpgcas-list/fpgcas-list.component';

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
    MasterSmeReviewComponent,
    FPCPreviousRunsComponent,
    EnoviaPreviousRunsComponent,
    MaterialPreviousRunsComponent,
    DatasetTabsComponent,
    FpcComponent,
    FpcTemplateSingleComponent,
    MaterialComponent,
    MaterialTemplateSingleComponent,
    HelpDeskComponent,
    HomeComponent,
    DragDirective,
    OnlyNumberDirective
  ],
    imports: [
        BrowserModule,
        AppRoutingModule,
        HttpClientModule,
        FormsModule,
        ReactiveFormsModule,
        AgGridModule,
        BrowserAnimationsModule,
        MatSelectModule,
        RouterModule,

        CreateDatasetComponent,

        MatRippleModule,
        MatMenuModule,
        MatButtonModule,
        MatIconModule,
        MatCardModule,
        MatTabsModule,
        MatSidenavModule,
        MatListModule,
        MatToolbarModule,
        MatTooltipModule,
        MatInputModule,
        MatTableModule,
        MatPaginatorModule,
        MatSortModule,
        MatProgressSpinnerModule,
        MatStepperModule,
        MatDialogModule,
        MatCheckboxModule,
        DragDropModule,
        MatRadioModule,
        MatSliderModule,
        MatDatepickerModule,
        MatNativeDateModule,
        MatGridListModule,
        MatTreeModule,
        ScrollingModule,
        DropdownModule,
        InputTextModule,
        MatProgressBarModule,
        MatExpansionModule,
        TabViewModule,
        ToastComponent,
        DatasetContainerComponent,
        FpcValueSelectorComponent,
        FpgcasListComponent
    ],
  providers: [ProductService, {
    provide: MAT_FORM_FIELD_DEFAULT_OPTIONS,
    useValue: {appearance: 'fill'}
  }, MessageService, DialogService],
  bootstrap: [AppComponent]
})
export class AppModule {
}
