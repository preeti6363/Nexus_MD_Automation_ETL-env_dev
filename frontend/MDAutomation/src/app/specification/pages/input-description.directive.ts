import { AfterViewInit, Directive, ElementRef, Input, OnChanges } from '@angular/core';

@Directive({
  selector: '[appInputDescription]',
  standalone: true
})
export class InputDescriptionDirective implements AfterViewInit, OnChanges {
  @Input() appInputDescription = '';
  @Input() appInputInvalid = false;

  constructor(private readonly element: ElementRef<HTMLElement>) {}

  ngAfterViewInit(): void {
    this.updateDescription();
  }

  ngOnChanges(): void {
    this.updateDescription();
  }

  private updateDescription(): void {
    // PrimeNG 17 does not forward aria-describedby from its host to the input.
    const input = this.element.nativeElement.querySelector('[role="combobox"], input[id]');
    input?.setAttribute('aria-describedby', this.appInputDescription);
    input?.setAttribute('aria-invalid', String(this.appInputInvalid));
  }
}
