import { Component, input, output } from '@angular/core';
import { ALL_GRADES, Grade, PASS_FAIL_GRADES } from '../core/models';

@Component({
  selector: 'app-grade-picker',
  standalone: true,
  template: `
    @if (mode() === 'pass-fail') {
      <div class="pf-grid" role="radiogroup" aria-label="Pass or Fail">
        @for (grade of passFailGrades; track grade) {
          <button
            type="button"
            class="grade-btn"
            [class.selected]="value() === grade"
            [class.pf-pass]="grade === 'PASS' && value() === grade"
            [class.pf-fail]="grade === 'FAIL' && value() === grade"
            [attr.aria-checked]="value() === grade"
            role="radio"
            (click)="valueChange.emit(grade)"
          >
            {{ grade === 'PASS' ? 'Pass' : 'Fail' }}
          </button>
        }
      </div>
    } @else {
      <div class="grade-grid" role="radiogroup" aria-label="Grade">
        @for (grade of grades; track grade) {
          <button
            type="button"
            class="grade-btn"
            [class.selected]="value() === grade"
            [attr.aria-checked]="value() === grade"
            role="radio"
            (click)="valueChange.emit(grade)"
          >
            {{ grade }}
          </button>
        }
      </div>
    }
  `,
  styles: `
    .grade-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 0.45rem;
    }
    .pf-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.6rem;
    }
    .grade-btn {
      min-height: 42px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface);
      font-weight: 600;
      cursor: pointer;
    }
    .grade-btn:hover {
      background: var(--surface-subtle);
    }
    .grade-btn.selected {
      background: var(--primary);
      border-color: var(--primary);
      color: #ffffff;
    }
    .grade-btn.pf-pass {
      background: var(--success);
      border-color: var(--success);
      color: #ffffff;
    }
    .grade-btn.pf-fail {
      background: var(--danger);
      border-color: var(--danger);
      color: #ffffff;
    }
  `,
})
export class GradePickerComponent {
  readonly grades = ALL_GRADES;
  readonly passFailGrades = PASS_FAIL_GRADES;
  readonly mode = input<'letter' | 'pass-fail'>('letter');
  readonly value = input<Grade | null>(null);
  readonly valueChange = output<Grade>();
}
