import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
  selector: 'app-specification-home',
  standalone: true,
  templateUrl: './specification-home.component.html',
  styleUrls: ['./specification-home.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationHomeComponent {}
