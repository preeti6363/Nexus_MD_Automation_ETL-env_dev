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
    new_arr_mastermatching: any = [];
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
export class mastermethodmatchseletion{
  mastermethodmatch: any =[];
}
export class mastermethodmatch{
  id: string;
  sourceLabel: String;
  existing_method_id: String;
  existing_reportable_parameter: String;

  JoinIndex: String;
  MASTER_GCAS: String;
  MASTER_VERSION: String;
  approve_match: String;
  dataload_id: String;
  enovia_tm_specifics: String;
  incoming_method_id: String;
  incoming_reportable_parameter: String;
  index1: String;
  method_gcas: String;
  nexus_parameter_list_id: String;
  part_description: String;
  part_gcas: String;
  part_type: String;
  source_label_s_field: String;
  temp_key: String;
  tm_gcas: String;
}
export class smereviewseletion{
  smereview: any =[];
}
export class masterSmeReviewError{
  MatchingErrorIndexes: any =[];
}
export class masterMatchError{
  MatchingErrorIndexes: any =[];
}
export class MatchingErrorIndexes{
  existing_method_id: String;
  existing_reportable_parameter: String;
}
export class modelAssignSeletion{
  modelAssign: any = [];
}
export class modelAssign{
  workItemId: any = [];
}
export class smereview{
  id: string;
  sourceLabel: String;
  testMethodID: String;
  testMethodDesc: String;
  parameterConsumableInstrument: String;
  refKey: String;
  refsys: String;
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
  old_fpp_nexus_product_version: String;
  category: String;
  created_by: String;
  ou: String;
  start_automation: Boolean;
}
export interface material{
  auto_print_label: boolean;
  title: String;
  source_site: String;
  target_site: String;
  change_request: String;
  product_id: String;
  enovia_product_revision: String;
  type_of_work: String;
  spec_version_status: String;
  sampling_plan_version_status: String;
  source_sites_nexus_version: String;
  is_auto_batch_release: Boolean;
  category: String;
  created_by: String;
  ou: String;
  start_automation: Boolean;
}
