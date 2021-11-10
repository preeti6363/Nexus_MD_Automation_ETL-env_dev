import { Injectable } from '@angular/core';
import { ChangeRequest } from '../model/body';
import { } from '../model/body'
import { environment } from 'src/environments/environment';
import { HttpClient, HttpHeaders, HttpErrorResponse } from '@angular/common/http';

@Injectable({
  providedIn: 'root'
})
export class CmtCheckerService {
  // summaryFrame: any = [];
  private httpOptions: any;
  outputFrame: any = [];

  constructor( private httpClient: HttpClient) {
    this.httpOptions = {
      headers: new HttpHeaders({'Content-Type': 'application/json'})
    };
  }
    public posCmt(body: ChangeRequest){
      const url = environment.apiUrl + 'mdauto/cmtcheckerapi/';
      console.log(body)
      return this.httpClient.post(url, body);
    }

    setSummaryFrame(body: Body) {​​​​​​​​
      this.outputFrame = body;
    }

    getSummaryFrame() {​​​​​​​​
      return this.outputFrame;
    }
   }
