import { NgIf } from '@angular/common';
import { ChangeDetectionStrategy, Component, Input } from '@angular/core';

@Component({
  selector: 'app-specification-container',
  standalone: true,
  templateUrl: './specification-container.component.html',
  styleUrls: ['./specification-container.component.scss'],
  imports: [NgIf],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationContainerComponent {
  @Input() title = '';
}
