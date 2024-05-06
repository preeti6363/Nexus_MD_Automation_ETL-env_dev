import {Component, Inject} from '@angular/core';
import {SESSION_STORAGE, StorageService} from 'ngx-webstorage-service';

@Component({
  selector: 'profile',
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent {

  username: any = '';
  constructor(@Inject(SESSION_STORAGE) private storage: StorageService) {
    this.username=storage.get('userid');
  }
}
