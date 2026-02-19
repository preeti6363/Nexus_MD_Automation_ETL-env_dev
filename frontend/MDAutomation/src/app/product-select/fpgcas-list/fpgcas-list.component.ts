import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormArray, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { InputTextModule } from 'primeng/inputtext';

@Component({
  selector: 'app-fpgcas-list',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, InputTextModule],
  templateUrl: './fpgcas-list.component.html',
  styleUrls: ['./fpgcas-list.component.css']
})
export class FpgcasListComponent {
  @Input() fpgcasArray!: FormArray;
  @Input() loading: boolean = false;

  @Output() removeItem = new EventEmitter<number>();

  onRemove(index: number): void {
    this.removeItem.emit(index);
  }

  asFormGroup(control: any): FormGroup {
    return control as FormGroup;
  }
}


