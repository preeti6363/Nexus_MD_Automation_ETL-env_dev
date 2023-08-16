import { Inject, Injectable } from '@angular/core';
import { ChangeRequest, user } from '../model/body';
import { saveFrame } from '../model/body'
import { environment } from 'src/environments/environment';
import { HttpClient, HttpHeaders, HttpErrorResponse } from '@angular/common/http';
import { catchError } from 'rxjs/operators';
import { Observable, throwError } from 'rxjs';
import { SESSION_STORAGE, StorageService } from 'ngx-webstorage-service';
import { ProductService } from './product.service';

@Injectable({
  providedIn: 'root'
})
export class AuditTrailService {
  private httpOptions: any;
  currentStgList: any = [];
  AuditFilter: any = false;
  AuditValues: any = '';
  saveFrame: any = [];
  // key that is used to access the data in local storageconst
  // STORAGE_KEY = this.productservice;

  constructor(private httpClient: HttpClient, @Inject(SESSION_STORAGE) private storage: StorageService, private productservice: ProductService) {
    this.httpOptions = {
      headers: new HttpHeaders({'Content-Type': 'application/json'})
    };
   }
   public getDataLoad(){
    const url = environment.apiUrl + 'mdauto/dataloadapi/';
    // console.log(body)
    return this.httpClient.get(url)
    .pipe(
      catchError(this.handleError)
    );
  }
  public postSaveData(body: saveFrame ){
    console.log(body)
    const url = environment.apiUrl + 'mdauto/savedataapi/';
    console.log(url)

    return this.httpClient.post(url, body);
  }

  private handleError(error: HttpErrorResponse) {
    if (error.status === 0) {
      // A client-side or network error occurred. Handle it accordingly.
      console.error('An error occurred:', error.error);
    } else {
      // The backend returned an unsuccessful response code.
      // The response body may contain clues as to what went wrong.
      console.error(
        `Backend returned code ${error.status}, body was: `, error.error);
    }
    // Return an observable with a user-facing error message.
    return throwError(
      'Something bad happened; please try again later.');
  }
  public clearStorage() : void{
    console.log('clearing storage without');
    this.storage.clear();
  }

  public clearStorageKey(username: string): void{
    console.log('clearing storage:');
    console.log(username)
    this.storage.remove(username);
  }

  public storeOnLocalStorage(username: string, data: string): void {

    // get array of tasks from local storage
    // this.currentStgList = this.storage.get(username) || [];
    // // push new task to array
    // this.currentStgList.push(
    //     username= username,
    //     data= data
    // );
    // insert updated array to local storage
    this.storage.set(username, data);
    console.log(this.storage.get(username) || 'LocaL storage is empty');
  }
  public getFromLocalStorage(username: string): string {
      console.log(this.storage.get(username) || 'LocaL storage is empty');
      return this.storage.get(username);
  }

setSaveFrame(body: saveFrame) {​​​​​​​​
  this.saveFrame = body;
}
getSaveFrame() {​​​​​​​​
  return this.saveFrame;
    }​​​​​​​​

}
