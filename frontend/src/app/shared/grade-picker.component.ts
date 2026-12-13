import { Component, input, output } from '@angular/core';
import { ALL_GRADES, Grade } from '../core/models';

@Component({
  selector: 'app-grade-picker',
  standalone: true,
  template: `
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
  `,
  styles: `
    .grade-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 0.45rem;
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
  `,
})
export class GradePickerComponent {
  readonly grades = ALL_GRADES;
  readonly value = input<Grade | null>(null);
  readonly valueChange = output<Grade>();
}
