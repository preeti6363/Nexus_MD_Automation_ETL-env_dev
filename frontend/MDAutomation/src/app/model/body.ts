export class Body{
    sitecode: any = [123];
    FpGCAS: any = [];
    CRCreate: any = [];
    CRExist: any = [];
}

export class SiteCode{
    SiteCode: any = [];
}
export class FpGCAS{
    FpGCAS: any = []
}
export class prodDetails{
    prodDetails: any = []
}
export class matchingFrame{
    //matchingFrame: any = [];
    match_store : any = [];
    tm_frame: any = [];
    master_match: any = [];
    tm_match_keys: any = [];
}

export class tmFrame{
    tm: any = [];
}

export class productFrame{
    product: any = [];
}

export class selectProduct{
    //product: any = [];
    product_load: any = [];
    product_api_call: any = [];
    finished_product: any = [];
    new_arr_mastermatching: any = [];
    prod_frame_masterframe: any = [];
    matches: any = [];
    tm_frame_masterReview: any = [];
    load_approval: any = [];
}

export class rawiProduct{
    product: any = [];
}

export class selectedTestMethods{
    testMethods: any = [];
    master_frame: any = [];
    new_arr_masterframe: any = [];
    product_load: any = [];
    tm_frame: any = [];
    tm_new_arr: any = [];
    prod_frame_masterframe: any = [];
}

export class rawiSelectProduct{
    ProductList: any = [];
}

export class selectedMM{
    selectedMM: any = [];
}

export class modelAssignFrame{
    //modelAssignFrame: any = [];
    review_frame: any = [];
    new_arr_mastermatching: any = [];
    master_tmrev: any = [];
    tm_frame_masterReview: any = [];
}

export class reviewFrame{
    //reviewFrame: any = [];
    master_review: any = [];
    tm_frame_masterReview: any = [];
}

export class user{
    user: any = [];
    //   password: any = [];
}

export class ChangeRequest{
    ChangeRequest: any = [123];
}

export class summaryFrame{
    summaryFrame: any = [];
}

export class login{
    username: any = [123];
    password: any = [];
}

export class masterFrame{
    masterFrame: any = [];
    //new_arr: any = [];
    product_load: any = [];
    product_api_call: any = [];
}

export class mastermatch{
    //mastermatch: any = [];
    test_methods: any = [];
    new_arr_masterframe: any = [];
    tm_frame_testmethod: any = [];
    product_load: any =[];
    product_api_call: any=[];
}

export class masterReview{
    //masterReview: any = [];
    match_store : any = [];
    tm_frame_mastermatching: any = [];
    tm_match_keys: any = [];
    new_arr_mastermatching: any = [];
}

export class saveFrame{
    saveFrame: any = [];
}
export interface previousRuns{
  category: String;
  change_request: String;
  created: string;
  created_by: String;
  department: String;
  details: String;
  filename: String
  id: Number;
  is_new_fpp_in_controlled_release: Boolean;
  is_old_fpp_in_controlled_release: Boolean;
  new_fpp_final_status: String;
  new_fpp_gcas: String;
  new_fpp_revision: String;
  old_fpp_gcas: String;
  old_fpp_revision: String;
  ou: String;
  status: String;
  title: String;
}
export interface fpc{
  title: String;
  department: String;
  change_request: String;
  new_fpp_gcas: String;
  new_fpp_revision: String;
  new_fpp_final_status: String;
  is_new_fpp_in_controlled_release: Boolean;
  old_fpp_gcas: String;
  old_fpp_revision: String;
  is_old_fpp_in_controlled_release: Boolean;
  category: String;
  created_by: String;
  ou: String;
}

export class UploadResponse{
  data: ResponseRows[];
  filename: string;

}
export interface ResponseRows{
  title: String;
  new_fpp_gcas: String;
  old_fpp_gcas: String;
  is_new_fpp_in_controlled_release: String;
  category: String;
  change_request: String;
  created: string;
  created_by: String;
  department: String;
  is_old_fpp_in_controlled_release: String;
  new_fpp_revision: String;
  old_fpp_revision: String;
  ou: String;
  automation_status: String;
  automation_details: String;
  target_environment: String;
  start_automation: String;
  template_name: String,
  template_version: String,
}
