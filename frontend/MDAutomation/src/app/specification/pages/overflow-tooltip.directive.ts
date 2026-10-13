import { Directive, ElementRef, inject } from '@angular/core';
import { Tooltip } from 'primeng/tooltip';

@Directive({
  selector: '[appOverflowTooltip]',
  standalone: true,
  host: {
    '(mouseenter)': 'showIfTruncated()',
    '(mouseleave)': 'hideTooltip()'
  }
})
export class OverflowTooltipDirective {
  private readonly element = inject(ElementRef<HTMLElement>);
  private readonly tooltip = inject(Tooltip);

  showIfTruncated(): void {
    const element = this.element.nativeElement;
    if (element.scrollWidth > element.clientWidth) {
      this.tooltip.show();
    }
  }

  hideTooltip(): void {
    this.tooltip.hide();
  }
}
