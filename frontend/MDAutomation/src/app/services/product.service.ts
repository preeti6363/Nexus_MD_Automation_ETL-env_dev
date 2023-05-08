import { Injectable } from '@angular/core';
import { catchError } from 'rxjs/internal/operators';
import { HttpClient, HttpHeaders, HttpErrorResponse } from '@angular/common/http';
import { observable, Observable, throwError } from 'rxjs';
import { map } from 'rxjs/operators';
import { Body, tmFrame, matchingFrame, productFrame, selectProduct, user, SiteCode, FpGCAS, prodDetails, productSelection } from '../model/body';
import { selectedTestMethods, rawiProduct, selectedMM, modelAssignFrame, reviewFrame, login, masterFrame } from '../model/body';
import { mastermatch, masterReview } from '../model/body';
import { environment } from 'src/environments/environment';
import { Token } from '@angular/compiler/src/ml_parser/lexer';
import { Router } from '@angular/router';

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
  // http options used for making API calls
  private httpOptions: any;
  // the actual JWT token
  public token: any;
  public productSampleId = new String('');
  public productSelectionObj = new productSelection();
  // the token expiration date
  public token_expires: any;
  // the username of the logged in user
  public username: any;
  // error messages received from the login attempt
  public errors: any = [];
  constructor(private httpClient: HttpClient) {
    this.httpOptions = {
      headers: new HttpHeaders({'Content-Type': 'application/json'})
    };
  }
  public postTMSelected(body: selectProduct){
    const url = environment.apiUrl + 'mdauto/transformapi/';
    return this.httpClient.post(url, body);
  }
  public postProd(body: prodDetails){
    const url = environment.apiUrl + 'mdauto/productapi/';
    this.productSampleId=body.SamplingPlanId;

    const obj: { SamplingPlanId: string, SourceLabel: string} = {
      SamplingPlanId: body.SamplingPlanId,
      SourceLabel: body.SourceLabel
    };
    this.productSelectionObj=obj;
    console.log(obj);
    return this.httpClient.post(url, body);
    // return this.httpClient.post(url, body, { observe: 'response', responseType: "json" });
  }
  public postTestMethod(body: selectedTestMethods){
    const url = environment.apiUrl + 'mdauto/testmethodapi/';
    return this.httpClient.post(url, body);
  }
  public postMethodMatch(body: matchingFrame){
    const url = environment.apiUrl + 'mdauto/matchingapi/';
    return this.httpClient.post(url, body);
  }
  public postMatchAssign(body: modelAssignFrame){
    const url = environment.apiUrl + 'mdauto/modelassignapi/';
    return this.httpClient.post(url, body);
  }
  public postSMEReview(body: reviewFrame ){
    const url = environment.apiUrl + 'mdauto/reviewapi/';
    return this.httpClient.post(url, body);
  }
  public postMasterFrame(body: masterFrame ){
    const url = environment.apiUrl + 'mdauto/masterframeapi/';
    return this.httpClient.post(url, body);
  }
  public postMasterMatch(body: mastermatch ){
    const url = environment.apiUrl + 'mdauto/mastermatchingapi/';
    return this.httpClient.post(url, body);
  }
  public postMasterReview(body: masterReview ){
    const url = environment.apiUrl + 'mdauto/masterReviewapi/';
    return this.httpClient.post(url, body);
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
    // console.log(user)
    this.httpClient.post(url, JSON.stringify(user), this.httpOptions).subscribe(
      data => {
        this.token = data;
        // console.log(this.token['token']= 'token')
        // console.log(this.updateData(this.token));
        // this.updateData(this.token);
        // this.updateData(data['token']);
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
        console.log(this.updateData(this.token));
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
  }

  private updateData(token: any) {
    this.token = token;
    this.errors = [];
    console.log(this.token)

    // decode the token to read the username and expiration timestamp
    const token_parts = this.token.split(/\./);
    // console.log(this.token_parts)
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
}
