import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DynamicDialogRef, DynamicDialogConfig } from 'primeng/dynamicdialog';
import { DropdownModule } from 'primeng/dropdown';
import { ButtonModule } from 'primeng/button';
import { ColumnSelectorData } from './column-selector-data.interface';

@Component({
  selector: 'app-column-selector-dialog',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    DropdownModule,
    ButtonModule
  ],
  templateUrl: './column-selector-dialog.component.html',
  styleUrls: ['./column-selector-dialog.component.css']
})
export class ColumnSelectorDialogComponent {
  selectedColumn: string = '';
  headerOptions: any[] = [];
  defaultColumnName: string = 'Finished Product Name';

  constructor(
    public ref: DynamicDialogRef,
    public config: DynamicDialogConfig
  ) {
    const data = this.config.data as ColumnSelectorData;
    this.headerOptions = data.headers.map(h => ({ label: h, value: h }));
    this.defaultColumnName = (data as any).defaultColumnName || 'Finished Product Name';
  }

  onCancel(): void {
    this.ref.close(null);
  }

  onAdd(): void {
    this.ref.close(this.selectedColumn);
  }
}
