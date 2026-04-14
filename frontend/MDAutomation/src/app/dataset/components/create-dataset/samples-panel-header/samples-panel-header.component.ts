import {Component, EventEmitter, Input, Output} from '@angular/core';
import {CommonModule} from '@angular/common';
import {FormControl, ReactiveFormsModule} from '@angular/forms';
import {InputSwitchModule} from 'primeng/inputswitch';
import {TooltipModule} from 'primeng/tooltip';
import {Button} from 'primeng/button';

@Component({
  selector: 'app-samples-panel-header',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    InputSwitchModule,
    TooltipModule,
    Button
  ],
  templateUrl: './samples-panel-header.component.html',
  styleUrls: ['./samples-panel-header.component.scss']
})
export class SamplesPanelHeaderComponent {

  @Input({required: true}) switchControl!: FormControl<boolean | null>;
  @Input({required: true}) showValidationMessage = false;
  @Output() createClicked = new EventEmitter<null>();

  onCreateClick(): void {
    this.createClicked.emit(null);
  }


}
