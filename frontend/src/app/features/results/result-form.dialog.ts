import { Component, computed, input, OnInit, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Attempt, Course, Grade, ResultCourseItem } from '../../core/models';
import { GradePickerComponent } from '../../shared/grade-picker.component';

export interface ResultDialogSaveEvent {
  mode: 'create' | 'edit';
  attemptId?: number;
  course_code: string;
  grade: Grade;
  attempt: number;
  academic_year: string | null;
  semester_taken: number | null;
}

@Component({
  selector: 'app-result-form-dialog',
  standalone: true,
  imports: [FormsModule, GradePickerComponent],
  template: `
    <div class="backdrop" (click)="close.emit()">
      <div
        class="dialog card"
        role="dialog"
        aria-modal="true"
        [attr.aria-label]="editAttempt() ? 'Edit result' : 'Add result'"
        (click)="$event.stopPropagation()"
      >
        <div class="dialog-header">
          <h2>{{ editAttempt() ? 'Edit Result' : 'Add Result' }}</h2>
          <button type="button" class="btn btn-sm" aria-label="Close dialog" (click)="close.emit()">
            ✕
          </button>
        </div>

        @if (errorMessage()) {
          <div class="alert alert-danger" role="alert">{{ errorMessage() }}</div>
        }

        <form (ngSubmit)="submit()">
          @if (!editAttempt()) {
            <div class="field">
              <label for="course-search">Course</label>
              <input
                id="course-search"
                type="search"
                placeholder="Type code or title (e.g. INTE 21323)"
                [ngModel]="courseQuery()"
                (ngModelChange)="onQueryChange($event)"
                name="courseQuery"
                autocomplete="off"
              />
              @if (filteredCourses().length > 0 && !selectedCourse()) {
                <ul class="suggestions" role="listbox">
                  @for (c of filteredCourses().slice(0, 8); track c.code) {
                    <li>
                      <button type="button" class="suggestion-btn" (click)="selectCourse(c)">
                        <strong>{{ c.code }}</strong> — {{ c.title }}
                      </button>
                    </li>
                  }
                </ul>
              }
            </div>
          }

          @if (selectedCourse(); as c) {
            <div class="derived-box">
              <div class="derived-title">
                <strong>{{ c.code }}</strong> — {{ c.title }}
                @if (!editAttempt()) {
                  <button type="button" class="link-btn" (click)="clearCourse()">Change</button>
                }
              </div>
              <div class="derived-meta">{{ derivedInfoLine() }}</div>
            </div>

            @if (attempt() >= 2) {
              <div class="alert alert-info">
                Re-sit attempt #{{ attempt() }}: per handbook rules, effective grade on a re-sit is
                capped at <strong>C (2.0)</strong>, and an earlier higher grade always stands.
              </div>
            }

            @if (needsSemester() || editAttempt()) {
              <div class="field">
                <label for="semester-taken">
                  Semester taken {{ needsSemester() ? '(required)' : '(optional override)' }}
                </label>
                <select
                  id="semester-taken"
                  [ngModel]="semesterTaken()"
                  (ngModelChange)="semesterTaken.set($event === null ? null : +$event)"
                  name="semesterTaken"
                >
                  <option [ngValue]="null">
                    {{ needsSemester() ? 'Select semester…' : 'Use default from course code' }}
                  </option>
                  @for (s of semesterChoices(); track s) {
                    <option [ngValue]="s">Semester {{ s }}</option>
                  }
                </select>
              </div>
            }

            <div class="field">
              <label>{{ isPassFail() ? 'Result (Pass / Fail)' : 'Grade' }}</label>
              <app-grade-picker
                [mode]="isPassFail() ? 'pass-fail' : 'letter'"
                [value]="grade()"
                (valueChange)="grade.set($event)"
              />
            </div>

            <div class="row-two">
              <div class="field">
                <label for="attempt-num">Attempt</label>
                <input
                  id="attempt-num"
                  type="number"
                  min="1"
                  [ngModel]="attempt()"
                  (ngModelChange)="attempt.set(+$event || 1)"
                  name="attempt"
                />
              </div>
              <div class="field">
                <label for="academic-year">Academic year (optional)</label>
                <input
                  id="academic-year"
                  type="text"
                  placeholder="e.g. 2024/25"
                  [ngModel]="academicYear()"
                  (ngModelChange)="academicYear.set($event)"
                  name="academicYear"
                />
              </div>
            </div>
          }

          @if (disabledReason()) {
            <p class="hint">{{ disabledReason() }}</p>
          }

          <div class="dialog-actions">
            <button type="button" class="btn" (click)="close.emit()">Cancel</button>
            <button
              type="submit"
              class="btn btn-primary"
              [disabled]="!!disabledReason() || saving()"
            >
              {{ saving() ? 'Saving…' : 'Save result' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  `,
  styles: `
    .backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.5);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1rem;
      z-index: 50;
    }
    .dialog {
      width: 100%;
      max-width: 480px;
      max-height: 90vh;
      overflow-y: auto;
    }
    .dialog-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 0.75rem;
    }
    .dialog-header h2 {
      margin: 0;
      font-size: 1.15rem;
    }
    .suggestions {
      list-style: none;
      margin: 0.25rem 0 0;
      padding: 0;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      max-height: 220px;
      overflow-y: auto;
      background: var(--surface);
    }
    .suggestion-btn {
      width: 100%;
      text-align: left;
      padding: 0.55rem 0.75rem;
      border: 0;
      border-bottom: 1px solid var(--border);
      background: transparent;
      cursor: pointer;
    }
    .suggestion-btn:hover {
      background: var(--surface-subtle);
    }
    .derived-box {
      background: var(--surface-subtle);
      border-radius: var(--radius-sm);
      padding: 0.7rem 0.85rem;
      margin-bottom: 0.9rem;
    }
    .derived-title {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      font-size: 0.95rem;
    }
    .derived-meta {
      font-size: 0.85rem;
      color: var(--text-muted);
      margin-top: 0.2rem;
    }
    .link-btn {
      border: 0;
      background: transparent;
      color: var(--primary);
      cursor: pointer;
      font-size: 0.85rem;
      font-weight: 600;
    }
    .row-two {
      display: grid;
      grid-template-columns: 1fr 1.6fr;
      gap: 0.75rem;
    }
    .hint {
      margin: 0 0 0.75rem;
      font-size: 0.85rem;
      color: var(--warning);
    }
    .dialog-actions {
      display: flex;
      justify-content: flex-end;
      gap: 0.5rem;
      margin-top: 0.5rem;
    }
  `,
})
export class ResultFormDialogComponent implements OnInit {
  readonly courses = input.required<Course[]>();
  readonly existingResults = input<ResultCourseItem[]>([]);
  readonly editCourse = input<Course | null>(null);
  readonly editAttempt = input<Attempt | null>(null);
  readonly saving = input(false);
  readonly errorMessage = input<string | null>(null);

  readonly save = output<ResultDialogSaveEvent>();
  readonly close = output<void>();

  readonly courseQuery = signal('');
  readonly selectedCourse = signal<Course | null>(null);
  readonly grade = signal<Grade | null>(null);
  readonly attempt = signal(1);
  readonly academicYear = signal('');
  readonly semesterTaken = signal<number | null>(null);

  ngOnInit(): void {
    const ec = this.editCourse();
    const ea = this.editAttempt();
    if (ec && ea) {
      this.selectedCourse.set(ec);
      this.grade.set(ea.grade);
      this.attempt.set(ea.attempt);
      this.academicYear.set(ea.academic_year ?? '');
      this.semesterTaken.set(ea.semester_taken);
    }
  }

  readonly filteredCourses = computed(() => {
    const q = this.courseQuery().trim().toLowerCase();
    const qCompact = q.replace(/\s+/g, '');
    const all = this.courses();
    if (!q) return all;
    return all.filter((c) => {
      const codeLower = c.code.toLowerCase();
      const codeCompact = codeLower.replace(/\s+/g, '');
      return (
        codeLower.includes(q) ||
        codeCompact.includes(qCompact) ||
        c.title.toLowerCase().includes(q)
      );
    });
  });

  readonly isPassFail = computed(() => {
    const c = this.selectedCourse();
    return c !== null && c.code.toUpperCase().startsWith('GNCT ') && !c.counts_gpa;
  });

  readonly needsSemester = computed(() => {
    const c = this.selectedCourse();
    return c !== null && (c.sem_digit === 3 || c.sem_digit === 4);
  });

  readonly semesterChoices = computed(() => {
    const c = this.selectedCourse();
    if (!c) return [1, 2, 3, 4, 5, 6, 7, 8];
    return [2 * (c.level - 1) + 1, 2 * (c.level - 1) + 2];
  });

  readonly derivedInfoLine = computed(() => {
    const c = this.selectedCourse();
    if (!c) return '';
    const semText =
      c.sem_digit === 1 || c.sem_digit === 2
        ? `Sem ${2 * (c.level - 1) + c.sem_digit}`
        : 'Pick semester';
    const statusLabel = c.status === 'C' ? 'Compulsory' : c.status === 'O' ? 'Optional' : 'Auxiliary';
    const gpaTag = c.counts_gpa ? '' : ' · Non-GPA';
    return `Year ${c.level} · ${semText} · ${c.credits} credits · ${statusLabel}${gpaTag}`;
  });

  readonly disabledReason = computed(() => {
    if (!this.selectedCourse()) return 'Select a course to continue.';
    if (this.needsSemester() && this.semesterTaken() === null) {
      return 'Pick the semester you took this course before saving.';
    }
    if (!this.grade()) return 'Choose a grade.';
    return null;
  });

  onQueryChange(q: string): void {
    this.courseQuery.set(q);
    if (this.selectedCourse()) {
      this.selectedCourse.set(null);
    }
  }

  selectCourse(course: Course): void {
    this.selectedCourse.set(course);
    this.courseQuery.set(`${course.code} — ${course.title}`);
    this.semesterTaken.set(null);
    this.grade.set(null);

    const existing = this.existingResults().find((r) => r.course.code === course.code);
    if (existing && existing.attempts.length > 0) {
      const maxAttempt = Math.max(...existing.attempts.map((a) => a.attempt));
      this.attempt.set(maxAttempt + 1);
      const lastSem = existing.attempts[existing.attempts.length - 1].semester_taken;
      if (lastSem !== null) {
        this.semesterTaken.set(lastSem);
      }
    } else {
      this.attempt.set(1);
    }
  }

  clearCourse(): void {
    this.selectedCourse.set(null);
    this.courseQuery.set('');
    this.semesterTaken.set(null);
    this.attempt.set(1);
  }

  submit(): void {
    const c = this.selectedCourse();
    const g = this.grade();
    if (!c || !g || this.disabledReason()) return;
    const ea = this.editAttempt();
    this.save.emit({
      mode: ea ? 'edit' : 'create',
      attemptId: ea?.id,
      course_code: c.code,
      grade: g,
      attempt: this.attempt(),
      academic_year: this.academicYear().trim() || null,
      semester_taken: this.semesterTaken(),
    });
  }
}
