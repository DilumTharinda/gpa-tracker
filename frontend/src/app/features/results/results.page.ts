import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { extractErrorMessage } from '../../core/error.interceptor';
import {
  Attempt,
  Course,
  CourseStatus,
  ResultCourseItem,
  ResultFilters,
  ResultsListResponse,
} from '../../core/models';
import { SessionService } from '../../core/session.service';
import { GpaBadgeComponent } from '../../shared/gpa-badge.component';
import { StatusChipComponent } from '../../shared/status-chip.component';
import { FilterBarComponent } from './filter-bar.component';
import { ResultDialogSaveEvent, ResultFormDialogComponent } from './result-form.dialog';

@Component({
  selector: 'app-results-page',
  standalone: true,
  imports: [
    FilterBarComponent,
    ResultFormDialogComponent,
    GpaBadgeComponent,
    StatusChipComponent,
  ],
  template: `
    <div class="results-page">
      <div class="header-row">
        <h1 class="page-title">Results</h1>
        <button type="button" class="btn btn-primary" (click)="openAdd()">+ Add result</button>
      </div>

      @if (warnings().length > 0) {
        <div class="alert alert-warning" role="status">
          @for (w of warnings(); track w) {
            <div>{{ w }}</div>
          }
        </div>
      }

      @if (error()) {
        <div class="alert alert-danger" role="alert">{{ error() }}</div>
      }

      <app-filter-bar [filters]="filters()" (filtersChange)="onFiltersChange($event)" />

      <div class="summary-bar card">
        <div>
          <span class="muted">GPA of this view: </span>
          <app-gpa-badge [gpa]="response()?.summary?.gpa ?? null" />
        </div>
        <div class="muted">
          {{ response()?.summary?.courses ?? 0 }} courses ·
          {{ response()?.summary?.counted_credits ?? 0 }} counted cr
        </div>
      </div>

      @if (loading()) {
        <p class="muted">Loading results…</p>
      } @else if ((response()?.items?.length ?? 0) === 0) {
        <div class="card empty-state">
          <p>No results match this filter.</p>
          <button type="button" class="btn btn-primary" (click)="openAdd()">Add your first result</button>
        </div>
      } @else {
        <div class="course-list">
          @for (item of response()!.items; track item.course.code) {
            <article class="result-card card">
              <div class="result-top">
                <div class="result-info">
                  <div class="course-code">
                    <strong>{{ item.course.code }}</strong>
                    <span class="course-title">{{ item.course.title }}</span>
                  </div>
                  <div class="meta-line">
                    <span>Y{{ item.course.level }}</span>
                    @if (item.overall_semester) {
                      <span>· Sem {{ item.overall_semester }}</span>
                    }
                    <span>· {{ item.course.credits }} cr</span>
                    <app-status-chip [status]="item.course.status" />
                    @if (!item.course.counts_gpa) {
                      <app-status-chip status="not in GPA" />
                    }
                    @if (item.attempts.length > 1) {
                      <span class="muted">
                        · {{ item.attempts.length }} attempts{{ item.is_capped ? ' (capped at C)' : '' }}
                      </span>
                    }
                  </div>
                </div>
                <div class="effective-grade" aria-label="Effective grade">
                  {{ item.effective_grade }}
                </div>
              </div>

              <div class="attempts-list">
                @for (att of item.attempts; track att.id) {
                  <div class="attempt-row">
                    <span class="attempt-meta">
                      Attempt {{ att.attempt }}: <strong>{{ att.grade }}</strong>
                      @if (att.academic_year) {
                        <span class="muted"> · {{ att.academic_year }}</span>
                      }
                    </span>
                    <div class="attempt-actions">
                      <button
                        type="button"
                        class="btn btn-sm"
                        (click)="openEdit(item.course, att)"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        class="btn btn-sm btn-danger"
                        (click)="deleteAttempt(att.id)"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                }
              </div>
            </article>
          }
        </div>
      }

      @if (dialogOpen()) {
        <app-result-form-dialog
          [courses]="courses()"
          [existingResults]="allResults()"
          [editCourse]="editingCourse()"
          [editAttempt]="editingAttempt()"
          [saving]="saving()"
          [errorMessage]="dialogError()"
          (save)="onDialogSave($event)"
          (close)="closeDialog()"
        />
      }
    </div>
  `,
  styles: `
    .header-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.75rem;
    }
    .header-row .page-title {
      margin: 0;
    }
    .summary-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
      margin-bottom: 0.9rem;
      background: var(--primary-soft);
      border-color: var(--primary-border);
    }
    .course-list {
      display: grid;
      grid-template-columns: 1fr;
      gap: 0.75rem;
    }
    @media (min-width: 1080px) {
      .course-list {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.9rem;
      }
    }
    .result-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 0.75rem;
    }
    .course-code {
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      align-items: baseline;
    }
    .course-title {
      font-weight: 500;
    }
    .meta-line {
      margin-top: 0.35rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.35rem;
      font-size: 0.84rem;
      color: var(--text-muted);
    }
    .effective-grade {
      font-size: 1.35rem;
      font-weight: 700;
      min-width: 2.5rem;
      text-align: right;
      color: var(--primary);
    }
    .attempts-list {
      margin-top: 0.7rem;
      padding-top: 0.6rem;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 0.4rem;
    }
    .attempt-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      font-size: 0.88rem;
    }
    .attempt-actions {
      display: flex;
      gap: 0.35rem;
    }
    .empty-state {
      text-align: center;
      padding: 2rem 1rem;
    }
  `,
})
export class ResultsPageComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly session = inject(SessionService);

  readonly filters = signal<ResultFilters>({ year: null, semester: null, status: null, q: '' });
  readonly response = signal<ResultsListResponse | null>(null);
  readonly allResults = signal<ResultCourseItem[]>([]);
  readonly courses = signal<Course[]>([]);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly warnings = signal<string[]>([]);

  readonly dialogOpen = signal(false);
  readonly editingCourse = signal<Course | null>(null);
  readonly editingAttempt = signal<Attempt | null>(null);
  readonly saving = signal(false);
  readonly dialogError = signal<string | null>(null);

  ngOnInit(): void {
    this.api.listCourses().subscribe({ next: (list) => this.courses.set(list) });

    this.route.queryParamMap.subscribe((params) => {
      const yearRaw = params.get('year');
      const semRaw = params.get('semester');
      const statusRaw = params.get('status') as CourseStatus | null;
      const q = params.get('q') ?? '';
      this.filters.set({
        year: yearRaw ? Number(yearRaw) : null,
        semester: semRaw ? Number(semRaw) : null,
        status: statusRaw === 'C' || statusRaw === 'O' || statusRaw === 'A' ? statusRaw : null,
        q,
      });
      this.loadResults();

      if (params.get('add') === '1') {
        this.openAdd();
      }
    });
  }

  private hasActiveFilters(): boolean {
    const f = this.filters();
    return f.year !== null || f.semester !== null || f.status !== null || f.q.trim().length > 0;
  }

  onFiltersChange(next: ResultFilters): void {
    this.filters.set(next);
    const queryParams: Record<string, string | number | null> = {
      year: next.year,
      semester: next.semester,
      status: next.status,
      q: next.q.trim() ? next.q.trim() : null,
      add: null,
    };
    this.router.navigate([], { relativeTo: this.route, queryParams });
  }

  loadResults(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.listResults(this.filters()).subscribe({
      next: (res) => {
        this.response.set(res);
        if (!this.hasActiveFilters()) {
          this.allResults.set(res.items);
        }
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(extractErrorMessage(err));
        this.loading.set(false);
      },
    });
  }

  loadAllResults(): void {
    if (!this.hasActiveFilters()) return;
    this.api.listResults().subscribe({
      next: (res) => this.allResults.set(res.items),
    });
  }

  openAdd(): void {
    this.editingCourse.set(null);
    this.editingAttempt.set(null);
    this.dialogError.set(null);
    this.dialogOpen.set(true);
    this.loadAllResults();
  }

  openEdit(course: Course, attempt: Attempt): void {
    this.editingCourse.set(course);
    this.editingAttempt.set(attempt);
    this.dialogError.set(null);
    this.dialogOpen.set(true);
  }

  closeDialog(): void {
    this.dialogOpen.set(false);
    this.editingCourse.set(null);
    this.editingAttempt.set(null);
  }

  onDialogSave(ev: ResultDialogSaveEvent): void {
    this.saving.set(true);
    this.dialogError.set(null);

    if (ev.mode === 'create') {
      this.api
        .createResult({
          course_code: ev.course_code,
          grade: ev.grade,
          attempt: ev.attempt,
          academic_year: ev.academic_year,
          semester_taken: ev.semester_taken,
        })
        .subscribe({
          next: (res) => {
            this.saving.set(false);
            this.warnings.set(res.warnings);
            this.closeDialog();
            this.session.showToast(`Saved ${ev.course_code} (${ev.grade})`);
            this.loadResults();
            this.loadAllResults();
          },
          error: (err) => {
            this.saving.set(false);
            this.dialogError.set(extractErrorMessage(err));
          },
        });
    } else if (ev.attemptId != null) {
      this.api
        .updateResult(ev.attemptId, {
          grade: ev.grade,
          attempt: ev.attempt,
          academic_year: ev.academic_year,
          semester_taken: ev.semester_taken,
        })
        .subscribe({
          next: () => {
            this.saving.set(false);
            this.closeDialog();
            this.session.showToast(`Updated ${ev.course_code}`);
            this.loadResults();
            this.loadAllResults();
          },
          error: (err) => {
            this.saving.set(false);
            this.dialogError.set(extractErrorMessage(err));
          },
        });
    }
  }

  deleteAttempt(id: number): void {
    this.api.deleteResult(id).subscribe({
      next: () => {
        this.session.showToast('Result deleted');
        this.loadResults();
        this.loadAllResults();
      },
      error: (err) => this.error.set(extractErrorMessage(err)),
    });
  }
}
