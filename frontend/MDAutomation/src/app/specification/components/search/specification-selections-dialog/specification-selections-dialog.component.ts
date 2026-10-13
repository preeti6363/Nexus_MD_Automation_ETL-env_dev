import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnDestroy, OnInit, Output, ViewChild
} from '@angular/core';
import { FormControl, Validators } from '@angular/forms';
import { BadgeModule } from 'primeng/badge';
import { ButtonModule } from 'primeng/button';
import { DialogModule } from 'primeng/dialog';
import { TableModule } from 'primeng/table';
import { Tooltip, TooltipModule } from 'primeng/tooltip';
import { Subject } from 'rxjs';
import { takeUntil } from 'rxjs/operators';

import { MdTextFieldComponent } from '../../../../shared/form/md-text-field/md-text-field.component';
import { SpecificationSelection, specificationSelectionKey } from '../../../models/specification-selection.model';
import { SpecificationStatusPipe } from '../pipes/specification-status.pipe';

@Component({
  selector: 'app-specification-selections-dialog',
  standalone: true,
  imports: [BadgeModule, ButtonModule, DialogModule, TableModule, TooltipModule, MdTextFieldComponent, SpecificationStatusPipe],
  templateUrl: './specification-selections-dialog.component.html',
  styleUrls: ['./specification-selections-dialog.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class SpecificationSelectionsDialogComponent implements OnInit, OnDestroy {
  @Input() visible = false;
  @Input() specifications: readonly SpecificationSelection[] = [];
  @Input() set title(value: string) {
    if (value !== this.titleControl.value) {
      this.titleControl.setValue(value, { emitEvent: false });
    }
  }

  @Output() readonly visibleChange = new EventEmitter<boolean>();
  @Output() readonly removeSpecification = new EventEmitter<SpecificationSelection>();
  @Output() readonly titleChange = new EventEmitter<string>();
  @Output() readonly createVersions = new EventEmitter<void>();
  @Output() readonly closed = new EventEmitter<void>();

  @ViewChild('dialog', { read: ElementRef }) private dialog?: ElementRef<HTMLElement>;
  @ViewChild('createTooltip', { read: Tooltip }) private createTooltip?: Tooltip;
  private readonly destroy$ = new Subject<void>();
  readonly titleControl = new FormControl('', {
    nonNullable: true,
    validators: [Validators.required, Validators.pattern(/\S/)]
  });
  readonly trackBySpecification = (_index: number, specification: SpecificationSelection): string =>
    specificationSelectionKey(specification);

  get tableValue(): SpecificationSelection[] {
    return [...this.specifications];
  }

  get canCreate(): boolean {
    return this.titleControl.valid && this.specifications.length > 0;
  }

  get createLabel(): string {
    return this.specifications.length > 1 ? 'Create new versions' : 'Create new version';
  }

  get createDisabledTooltip(): string {
    return this.titleControl.value.trim()
      ? 'Select at least one specification.'
      : 'Enter a title for your specification set.';
  }

  ngOnInit(): void {
    this.titleControl.valueChanges.pipe(takeUntil(this.destroy$)).subscribe((value) => this.titleChange.emit(value));
  }

  requestCreate(): void {
    if (this.canCreate) {
      this.createVersions.emit();
    }
  }

  requestRemove(specification: SpecificationSelection): void {
    this.removeSpecification.emit(specification);
    // The row being removed owns focus; return it to a stable control.
    this.focusTitle();
  }

  focusTitle(): void {
    this.dialog?.nativeElement.querySelector<HTMLInputElement>('#specification-set-title')?.focus();
  }

  showCreateTooltip(): void {
    // PrimeNG otherwise binds focus to the disabled child button instead of this wrapper.
    if (!this.canCreate) {
      this.createTooltip?.activate();
    }
  }

  hideCreateTooltip(): void {
    this.createTooltip?.deactivate();
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
