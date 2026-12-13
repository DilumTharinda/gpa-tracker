import { Component, computed, input } from '@angular/core';

export type ChipTone = 'success' | 'danger' | 'warning' | 'neutral' | 'primary';

@Component({
  selector: 'app-status-chip',
  standalone: true,
  template: `<span class="chip" [class]="'chip ' + tone()">{{ label() }}</span>`,
  styles: `
    .chip {
      display: inline-flex;
      align-items: center;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      white-space: nowrap;
    }
    .success {
      background: var(--success-soft);
      color: var(--success);
    }
    .danger {
      background: var(--danger-soft);
      color: var(--danger);
    }
    .warning {
      background: var(--warning-soft);
      color: var(--warning);
    }
    .primary {
      background: var(--primary-soft);
      color: var(--primary);
    }
    .neutral {
      background: var(--neutral-soft);
      color: var(--neutral);
    }
  `,
})
export class StatusChipComponent {
  readonly status = input.required<string>();

  readonly label = computed(() => {
    switch (this.status()) {
      case 'met':
        return 'Met';
      case 'not_met':
        return 'Not met';
      case 'in_progress':
        return 'In progress';
      case 'unknown':
        return 'Unknown';
      case 'secured':
        return 'Secured';
      case 'achievable':
        return 'Achievable';
      case 'not_achievable':
        return 'Not achievable';
      case 'C':
        return 'Compulsory';
      case 'O':
        return 'Optional';
      case 'A':
        return 'Auxiliary';
      default:
        return this.status();
    }
  });

  readonly tone = computed<ChipTone>(() => {
    switch (this.status()) {
      case 'met':
      case 'secured':
        return 'success';
      case 'not_met':
      case 'not_achievable':
        return 'danger';
      case 'in_progress':
      case 'achievable':
        return 'primary';
      case 'C':
        return 'primary';
      case 'O':
      case 'A':
      case 'unknown':
      default:
        return 'neutral';
    }
  });
}
