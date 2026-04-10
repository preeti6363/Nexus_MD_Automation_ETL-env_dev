import { Component } from '@angular/core';

import { RecentRunsComponent } from '../components/recent-runs/recent-runs/recent-runs.component';

@Component({
  selector: 'app-recent-runs-page',
  standalone: true,
  imports: [RecentRunsComponent],
  template: '<app-recent-runs></app-recent-runs>'
})
export class RecentRunsPageComponent {}

