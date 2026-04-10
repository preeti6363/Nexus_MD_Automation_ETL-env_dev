import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';
import { SelectItem } from 'primeng/api';

@Injectable()
export class DatasetOptionsFacade {
  // batch
  private readonly loadingPVSubject = new BehaviorSubject<boolean>(false);
  private readonly productVariantsSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly inspectionTypesSubject = new BehaviorSubject<SelectItem[]>([]);

  // common
  private readonly levelsSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly loadingSubject = new BehaviorSubject<boolean>(false);
  private readonly productVariantSelectedSubject = new BehaviorSubject<boolean>(false);
  private readonly validProductProvidedSubject = new BehaviorSubject<boolean>(false);

  // samples
  private readonly processStagesSubject = new BehaviorSubject<SelectItem[]>([]);
  private readonly sourceLabelsSubject = new BehaviorSubject<SelectItem[]>([]);

  // batch
  validProductProvided$: Observable<boolean> = this.validProductProvidedSubject.asObservable();
  loadingPV$: Observable<boolean> = this.loadingPVSubject.asObservable();
  productVariants$: Observable<SelectItem[]> = this.productVariantsSubject.asObservable();
  inspectionTypes$: Observable<SelectItem[]> = this.inspectionTypesSubject.asObservable();

  // common
  productVariantSelected$: Observable<boolean> = this.productVariantSelectedSubject.asObservable();
  loading$: Observable<boolean> = this.loadingSubject.asObservable();
  levels$: Observable<SelectItem[]> = this.levelsSubject.asObservable();

  // samples
  processStages$: Observable<SelectItem[]> = this.processStagesSubject.asObservable();
  sourceLabels$: Observable<SelectItem[]> = this.sourceLabelsSubject.asObservable();

  reset(): void {
    this.setValidProductProvided(false);
    this.setProductVariantSelected(false);
    this.setLoadingPV(false);
    this.clearProductVariants();
    this.clearInspectionTypes();
    this.setLoading(false);
    this.clearLevels();
    this.clearProcessStages();
    this.clearSourceLabels();
  }

  setValidProductProvided(valid: boolean): void {
    this.validProductProvidedSubject.next(valid);
  }

  setProductVariantSelected(selected: boolean): void {
    this.productVariantSelectedSubject.next(selected);
  }

  setLoadingPV(loading: boolean): void {
    this.loadingPVSubject.next(loading);
  }

  setProductVariants(items: SelectItem[]): void {
    this.productVariantsSubject.next(items);
  }

  setInspectionTypes(items: SelectItem[]): void {
    this.inspectionTypesSubject.next(items);
  }

  setLoading(loading: boolean): void {
    this.loadingSubject.next(loading);
  }

  setLevels(items: SelectItem[]): void {
    this.levelsSubject.next(items);
  }

  setProcessStages(items: SelectItem[]): void {
    this.processStagesSubject.next(items);
  }

  setSourceLabels(items: SelectItem[]): void {
    this.sourceLabelsSubject.next(items);
  }

  clearProductVariants(): void {
    this.productVariantsSubject.next([]);
  }

  clearInspectionTypes(): void {
    this.inspectionTypesSubject.next([]);
  }

  clearLevels(): void {
    this.levelsSubject.next([]);
  }

  clearProcessStages(): void {
    this.processStagesSubject.next([]);
  }

  clearSourceLabels(): void {
    this.sourceLabelsSubject.next([]);
  }
}

