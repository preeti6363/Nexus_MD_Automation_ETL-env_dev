import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders, HttpErrorResponse } from '@angular/common/http';
import {
  Body,
  tmFrame,
  matchingFrame,
  productFrame,
  selectProduct,
  user,
  SiteCode,
  FpGCAS,
  prodDetails,
  previousRuns,
  fpc,
  material,
  mastermethodmatch,
  mastermethodmatchseletion,
  smereviewseletion,
  modelAssignSeletion,
  masterSmeReviewError,
  masterMatchError
} from '../model/body';
import { selectedTestMethods, rawiProduct, selectedMM, modelAssignFrame, reviewFrame, login, masterFrame } from '../model/body';
import { mastermatch, masterReview } from '../model/body';
import { environment } from 'src/environments/environment';
import { Router } from '@angular/router';
import { AuditTrailService } from '../services/audit-trail.service';

@Injectable({
  providedIn: 'root'
})
export class ProductService {
  productSelect = new Body();
  rawiProductSelect = new rawiProduct();
  productFrame = new productFrame();
  tmFrame = new tmFrame();
  tmBody: any = [];
  prodBody: any = [];
  MMBody: any = [];
  MABody: any = [];
  REVBody: any = [];
  masterBody: any = [];
  masterMatch: any = [];
  masterReview: any = [];
  masterMethodMatchSelection: any = [];
  methodMatchSelection: any = [];
  smeReviewSelection: any = [];
  masterSmeReviewError: any = [];
  masterMatchError: any = [];
  masterSmeReviewSelection: any = [];
  modelAssignSelection: any = [];
  // http options used for making API calls
  private httpOptions: any;
  // the actual JWT token
  public token: any;
  res: any = [];
  // the token expiration date
  public token_expires: any;
  // the username of the logged in user
  public username: any;
  // error messages received from the login attempt
  public errors: any = [];
  constructor(private httpClient: HttpClient ,private AuditTrailService: AuditTrailService) {
    this.httpOptions = {
      headers: new HttpHeaders({'Content-Type': 'application/json'})
    };
  }
  public postTMSelected(body: selectProduct){
    const url = environment.apiUrl + 'mdauto/transformapi/';
    return this.httpClient.post(url, '{"finished_product":'+JSON.stringify(body.finished_product)
      +', "new_arr_mastermatching": '+ JSON.stringify(body.new_arr_mastermatching)
      +', "product_load":'+JSON.stringify(body.product_load)
      +', "load_approval":'+JSON.stringify(body.load_approval)
      +', "matches":'+JSON.stringify(body.matches)
      +', "tm_frame_masterReview": '+JSON.stringify(body.tm_frame_masterReview)
      +', "product_api_call": '+JSON.stringify(body.product_api_call)
      +', "prod_frame_masterframe": '+JSON.stringify(body.prod_frame_masterframe)+'}');
    //return this.httpClient.post(url, body);
  }
  public postSamplingPlanShortcutCheck(body: { username: string; sampling_plan_id: string }) {
    const url = environment.apiUrl + 'mdauto/samplingplanshortcutcheckapi/';
    return this.httpClient.post(url, body);
  }
  public postSamplingPlanShortcutLoad(body: { username: string; sampling_plan_id: string; load_approval: boolean }) {
    const url = environment.apiUrl + 'mdauto/samplingplanshortcutloadapi/';
    return this.httpClient.post(url, body);
  }
  public triggerFPCRun(filename:string){
    const url = environment.apiUrl + 'api/copyfpc/trigger/?filename='+filename;
    return this.httpClient.post(url,'');
  }
  public triggerMaterialRun(filename:string){
    const url = environment.apiUrl + 'api/copymaterial/trigger/?filename='+filename;
    return this.httpClient.post(url, '');
  }
  public fetchFPCPreviousRuns(){
    const url = environment.apiUrl + 'api/copyfpc/items/';
    return this.httpClient.get<previousRuns>(url);
  }
  public fetchMaterialPreviousRuns(){
    const url = environment.apiUrl + 'api/copymaterial/items/';
    return this.httpClient.get<previousRuns>(url);
  }
  public fetchEnoviaPreviousRuns(){
    const url = environment.apiUrl + 'api/copyenovia/items/';
    return this.httpClient.get<previousRuns>(url);
  }
  public fetchChangeRequests(){
    const url = environment.apiUrl + 'api/nexus/change_request_list';
    return this.httpClient.get(url);
  }
  public fetchSitesOptions(){
    const url = environment.apiUrl + 'api/nexus/department_list/';
    return this.httpClient.get(url);
  }
  public fpcupload(file: File, cr: string, user_id: string, department: string, upload: string, filename: string){
    const url = environment.apiUrl + 'api/copyfpc/upload/';
    const formData = new FormData();
    formData.append('file', file);
    formData.append('change_request', cr);
    formData.append('department', department);
    formData.append('user_id', user_id);
    formData.append('upload', upload);
    formData.append('filename', filename);
    return this.httpClient.post(url, formData)
  }
  public fpc(body: fpc){
    const url = environment.apiUrl + 'api/copyfpc/items/';
    return this.httpClient.post(url, body);
  }
  public material(body: material){
    const url = environment.apiUrl + 'api/copymaterial/items/';
    return this.httpClient.post(url, body);
  }
  public materialupload(file: File, cr: string, user_id: string, department: string, upload: string, filename: string){
    const url = environment.apiUrl + 'api/copymaterial/upload/';
    const formData = new FormData();
    formData.append('file', file);
    formData.append('change_request', cr);
    formData.append('department', department);
    formData.append('user_id', user_id);
    formData.append('upload', upload);
    formData.append('filename', filename);
    return this.httpClient.post(url, formData)
  }
  public postPreviousRuns(body: prodDetails){
    const url = environment.apiUrl + 'api/copyfpc/items/';
    return this.httpClient.post(url, body);
  }
  public postProd(body: prodDetails){
    const url = environment.apiUrl + 'mdauto/productapi/';
    return this.httpClient.post(url, body);
    // return this.httpClient.post(url, body, { observe: 'response', responseType: "json" });
  }
  public postTestMethod(body: selectedTestMethods){
    const url = environment.apiUrl + 'mdauto/testmethodapi/';
    return this.httpClient.post(url, '{"master_frame":'+JSON.stringify(body.master_frame)
      +', "new_arr_masterframe": '+ JSON.stringify(body.new_arr_masterframe)
      +', "product_load":'+JSON.stringify(body.product_load)
      +', "tm_frame": '+JSON.stringify(body.tm_frame)
      +', "tm_new_arr": '+JSON.stringify(body.tm_new_arr)
      +', "prod_frame_masterframe": '+JSON.stringify(body.prod_frame_masterframe)+'}');
    //return this.httpClient.post(url, body);
  }
  public postMethodMatch(body: matchingFrame){
    const url = environment.apiUrl + 'mdauto/matchingapi/';
    return this.httpClient.post(url, '{"match_store":'+JSON.stringify(body.match_store) +', "tm_frame": '+ JSON.stringify(body.tm_frame)
    +', "master_match": '+ JSON.stringify(body.master_match) +', "new_arr_mastermatching": '+ JSON.stringify(body.new_arr_mastermatching)
    +', "tm_match_keys":'+JSON.stringify(body.tm_match_keys)+'}');
    //return this.httpClient.post(url, body);
  }
  public postMatchAssign(body: modelAssignFrame){
    const url = environment.apiUrl + 'mdauto/modelassignapi/';
    return this.httpClient.post(url, '{"review_frame":'+JSON.stringify(body.review_frame)
    +', "new_arr_mastermatching": '+ JSON.stringify(body.new_arr_mastermatching)
    +', "master_tmrev": '+ JSON.stringify(body.master_tmrev)
    +', "tm_frame_masterReview":'+JSON.stringify(body.tm_frame_masterReview)+'}');
    //return this.httpClient.post(url, body);
  }
  public postSMEReview(body: reviewFrame ){
    const url = environment.apiUrl + 'mdauto/reviewapi/';
    return this.httpClient.post(url, '{"master_review":'+JSON.stringify(body.master_review)
    +', "tm_frame_masterReview":'+JSON.stringify(body.tm_frame_masterReview)+'}');
    //return this.httpClient.post(url, body);
  }
  public postMasterFrame(body: masterFrame ){
    const url = environment.apiUrl + 'mdauto/masterframeapi/';
    //return this.httpClient.post(url, '{"product":'+JSON.stringify(body.masterFrame) +', "product_load":'+JSON.stringify(body.product_load)+'}');
    return this.httpClient.post(url, '{"product":'+JSON.stringify(body.masterFrame) +', "product_load":'+JSON.stringify(body.product_load)+' ,"product_api_call":'+JSON.stringify(body.product_api_call) +'}');
  }
  public postMasterMatch(body: mastermatch ){
    const url = environment.apiUrl + 'mdauto/mastermatchingapi/';
    return this.httpClient.post(url, '{"testMethods":'+JSON.stringify(body.test_methods) +', "new_arr_masterframe": '+ JSON.stringify(body.new_arr_masterframe) +', "tm_frame_testmethod":'+JSON.stringify(body.tm_frame_testmethod)+',"product_api_call":'+JSON.stringify(body.product_api_call)+', "product_load":'+JSON.stringify(body.product_load)+'}');
    //return this.httpClient.post(url, body);
  }
  public postMasterReview(body: masterReview ){
    const url = environment.apiUrl + 'mdauto/masterReviewapi/';
    return this.httpClient.post(url, '{"match_store":'+JSON.stringify(body.match_store) +', "tm_frame_mastermatching": '+ JSON.stringify(body.tm_frame_mastermatching)
    +', "tm_match_keys": '+ JSON.stringify(body.tm_match_keys)
    +', "new_arr_mastermatching":'+JSON.stringify(body.new_arr_mastermatching)+'}');
    //return this.httpClient.post(url, body);
  }
  public getsamlresponseapi(body: login){
    const url = environment.apiUrl + 'mdauto/getsamlresponseapi/';
    return this.httpClient.post(url, body);
  }
  public getretainresponseapi(){
    const url = environment.apiUrl + 'mdauto/retaintemplate/';
    return this.httpClient.get(url);
  }
  public postLogin(body: login ){
    const url = environment.apiUrl + 'mdauto/loginapi/';
    // this.username = body.username
    this.token = body.username
    return this.httpClient.post(url, body);
  }
  // Uses http.post() to get an auth token from djangorestframework-jwt endpoint
  public login(user: any) {
    const url = environment.apiUrl + 'api-token-auth/';
    this.httpClient.post(url, JSON.stringify(user), this.httpOptions).subscribe(
      data => {
        this.token = data;
      },
      err => {
        this.errors = err['error'];
      }
    );
  }

  // Refreshes the JWT token, to extend the time the user is logged in
  public refreshToken() {
    const url = environment.apiUrl + 'api-token-refresh/';
    this.httpClient.post(url, JSON.stringify({token: this.token}), this.httpOptions).subscribe(
      (data) => {
        this.token = data;
        this.updateData(this.token);
        // this.updateData(data['token']);
      },
      err => {
        this.errors = err['error'];
      }
    );
  }

  public logout() {
    this.token = null;
    this.token_expires = null;
    this.username = null;
    this.AuditTrailService.clearStorage();
  }

  private updateData(token: any) {
    this.token = token;
    this.errors = [];

    // decode the token to read the username and expiration timestamp
    const token_parts = this.token.split(/\./);
    const token_decoded = JSON.parse(window.atob(this.token[1]));
    this.token_expires = new Date(token_decoded.exp * 1000);
    this.username = token_decoded.username;
  }

  // Uses http.get() to load data from a single API endpoint
  list() {
    const url = environment.apiUrl + 'mdauto/api/posts';
    return this.httpClient.get(url);
    // return environment.apiUrl +
    // return this.httpClient.get('mdauto/api/posts');
  }

  // send a POST request to the API to create a new data object
  create(post: any, token: any) {
    const url = environment.apiUrl + 'mdauto/api/posts';
    return this.httpClient.post(url, JSON.stringify(post), this.getHttpOptions());
  }

  // helper function to build the HTTP headers
  getHttpOptions() {
    return {
      headers: new HttpHeaders({
        'Content-Type': 'application/json',
        'Authorization': 'JWT ' + this.token
      })
    };
  }

  setProductSelect(body: Body) {
    this.prodBody = body;
  }
  getProductSelect() {
    return this.prodBody;
  }
  setRawiProducts(body: rawiProduct) {
    // saves collection of raw and intermediate products selected
    this.rawiProductSelect = body;
  }
  getRawiProducts(body: rawiProduct) {
    // retrieves collection of raw and intermediate products selected
    this.rawiProductSelect = body;
  }
  setProductFrame(body: productFrame) {
    this.prodBody = body;
  }
  getProductFrame() {
    return this.prodBody;
  }
  getTMFrame() {
    return this.tmBody;
  }
  setTMFrame(body: Body) {
    this.tmBody = body;
  }
  setMMFrame(body: selectedMM) {
    this.MMBody = body;
  }
  getMMFrame() {
    return this.MMBody;
  }
  setMAFrame(body: modelAssignFrame) {
    this.MABody = body;
  }
  getMAFrame() {
    return this.MABody;
  }
  setReviewFrame(body: reviewFrame) {
    this.REVBody = body;
  }
  getReviewFrame() {
    return this.REVBody;
  }
  setMasterFrame(body: masterFrame) {
    this.masterBody = body;
  }
  getMasterFrame() {
    return this.masterBody;
  }
  setMasterMatch(body: mastermatch) {
    this.masterMatch = body;
  }
  getMasterMatch() {
    return this.masterMatch;
  }
  setMasterReview(body: masterReview) {
    this.masterReview = body;
  }
  getMasterReview() {
    return this.masterReview;
  }
  getMasterMethodMatchSelection(){
    return this.masterMethodMatchSelection;
  }
  setMasterMethodMatchSelection(body: mastermethodmatchseletion){
    this.masterMethodMatchSelection = body;
  }
  getMethodMatchSelection(){
    return this.methodMatchSelection;
  }
  setMethodMatchSelection(body: mastermethodmatchseletion){
    this.methodMatchSelection = body;
  }
  getMasterSmeReviewSelection(){
    return this.masterSmeReviewSelection;
  }
  setMasterSmeReviewSelection(body: smereviewseletion){
    this.masterSmeReviewSelection = body;
  }
  getModelAssignSelection(){
    return this.modelAssignSelection;
  }
  setModelAssignSelection(body: modelAssignSeletion){
    this.modelAssignSelection = body;
  }
  getSmeReviewSelection(){
    return this.smeReviewSelection;
  }
  setSmeReviewSelection(body: smereviewseletion){
    this.smeReviewSelection = body;
  }
  resetSelections(){
    this.masterMethodMatchSelection=null;
    this.methodMatchSelection=null;
    this.smeReviewSelection=null;
  }
  setMasterSmeReviewError(body: masterSmeReviewError){
    this.masterSmeReviewError = body
  }
  getMasterSmeReviewError(){
    return this.masterSmeReviewError;
  }
  setMasterMatchError(body: masterMatchError){
    this.masterMatchError = body
  }
  getMasterMatchError(){
    return this.masterMatchError;
  }
}
