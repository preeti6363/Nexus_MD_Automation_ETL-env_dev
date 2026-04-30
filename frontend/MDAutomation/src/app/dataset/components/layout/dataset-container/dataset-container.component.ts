import {Component, Input} from "@angular/core";
import {NgIf} from "@angular/common";

@Component({
  selector: 'app-dataset-container',
  standalone: true,
  templateUrl: './dataset-container.component.html',
  imports: [
    NgIf
  ],
  styleUrls: ['./dataset-container.component.scss']
})
export class DatasetContainerComponent {
  @Input()
  title: string;
}
