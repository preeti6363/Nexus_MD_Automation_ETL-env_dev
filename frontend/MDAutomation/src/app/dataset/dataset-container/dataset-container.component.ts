import {Component, Input} from "@angular/core";

@Component({
  selector: 'app-dataset-container',
  standalone: true,
  templateUrl: './dataset-container.component.html',
  styleUrls: ['./dataset-container.component.scss']
})
export class DatasetContainerComponent {
  @Input()
  title: string = 'Batches & Samples';
}
