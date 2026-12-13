import { Component, computed, input } from '@angular/core';

@Component({
  selector: 'app-gpa-badge',
  standalone: true,
  template: `<span class="gpa-value" [class.large]="size() === 'lg'">{{ formatted() }}</span>`,
  styles: `
    .gpa-value {
      font-variant-numeric: tabular-nums;
      font-weight: 700;
    }
    .gpa-value.large {
      font-size: 2.6rem;
      line-height: 1.1;
      letter-spacing: -0.02em;
    }
  `,
})
export class GpaBadgeComponent {
  readonly gpa = input<number | null>(null);
  readonly size = input<'sm' | 'lg'>('sm');

  readonly formatted = computed(() => {
    const v = this.gpa();
    return v === null || v === undefined ? '—' : v.toFixed(2);
  });
}
