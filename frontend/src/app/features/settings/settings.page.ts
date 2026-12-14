import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { extractErrorMessage } from '../../core/error.interceptor';
import { Course, CourseStatus, DegreeTrack } from '../../core/models';
import { SessionService } from '../../core/session.service';
import { StatusChipComponent } from '../../shared/status-chip.component';

@Component({
  selector: 'app-settings-page',
  standalone: true,
  imports: [FormsModule, StatusChipComponent],
  template: `
    <div class="settings-page">
      <h1 class="page-title">Settings</h1>

      @if (error()) {
        <div class="alert alert-danger" role="alert">{{ error() }}</div>
      }

      <div class="settings-grid">
        <form class="card" (ngSubmit)="saveSettings()">
          <h2 class="section-title">Degree Configuration</h2>

          <div class="field">
            <label for="degree-track">Degree track</label>
            <select
              id="degree-track"
              [ngModel]="degreeTrack()"
              (ngModelChange)="degreeTrack.set($event)"
              name="degreeTrack"
            >
              <option value="HONS_IT">BSc Hons (IT) — 4-year</option>
              <option value="BSC_IT">BSc (IT) — 3-year exit</option>
            </select>
          </div>

          <div class="field">
            <label for="entry-year">Entry academic year (start year, e.g. 2023 for 2023/24)</label>
            <input
              id="entry-year"
              type="number"
              min="2000"
              max="2100"
              placeholder="e.g. 2023"
              [ngModel]="entryYear()"
              (ngModelChange)="entryYear.set($event === '' || $event === null ? null : +$event)"
              name="entryYear"
            />
          </div>

          <label class="checkbox-row">
            <input
              type="checkbox"
              [ngModel]="countNonGpa()"
              (ngModelChange)="countNonGpa.set($event)"
              name="countNonGpa"
            />
            <span>Count non-GPA credits toward eligibility credit totals (72 / 102 / 132)</span>
          </label>

          <button type="submit" class="btn btn-primary" [disabled]="saving()">
            {{ saving() ? 'Saving…' : 'Save settings' }}
          </button>
        </form>

        <section class="card">
          <h2 class="section-title">Custom Courses</h2>
          <p class="muted">
            Add courses not in the seeded 2023/2024 IT catalogue. Seeded courses cannot be deleted.
          </p>

          <form class="custom-form" (ngSubmit)="addCustomCourse()">
            <div class="row-two">
              <div class="field">
                <label for="custom-code">Course code</label>
                <input
                  id="custom-code"
                  type="text"
                  placeholder="INTE 32993"
                  [ngModel]="newCode()"
                  (ngModelChange)="newCode.set($event)"
                  name="newCode"
                  required
                />
              </div>
              <div class="field">
                <label for="custom-status">Status</label>
                <select
                  id="custom-status"
                  [ngModel]="newStatus()"
                  (ngModelChange)="newStatus.set($event)"
                  name="newStatus"
                >
                  <option value="C">Compulsory (C)</option>
                  <option value="O">Optional (O)</option>
                  <option value="A">Auxiliary (A)</option>
                </select>
              </div>
            </div>

            <div class="field">
              <label for="custom-title">Title</label>
              <input
                id="custom-title"
                type="text"
                placeholder="Course title"
                [ngModel]="newTitle()"
                (ngModelChange)="newTitle.set($event)"
                name="newTitle"
                required
              />
            </div>

            <label class="checkbox-row">
              <input
                type="checkbox"
                [ngModel]="newCountsGpa()"
                (ngModelChange)="newCountsGpa.set($event)"
                name="newCountsGpa"
              />
              <span>Counts toward GPA</span>
            </label>

            <button type="submit" class="btn btn-primary">Add custom course</button>
          </form>

          @if (customCourses().length > 0) {
            <div class="custom-list">
              @for (c of customCourses(); track c.code) {
                <div class="custom-row">
                  <div>
                    <strong>{{ c.code }}</strong> — {{ c.title }}
                    <div class="custom-meta">
                      <span>Y{{ c.level }} · {{ c.credits }} cr</span>
                      <app-status-chip [status]="c.status" />
                      @if (!c.counts_gpa) {
                        <app-status-chip status="not in GPA" />
                      }
                    </div>
                  </div>
                  <button
                    type="button"
                    class="btn btn-sm btn-danger"
                    (click)="deleteCustomCourse(c.code)"
                  >
                    Delete
                  </button>
                </div>
              }
            </div>
          }
        </section>
      </div>
    </div>
  `,
  styles: `
    .settings-page {
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }
    .settings-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 1rem;
      align-items: start;
    }
    @media (min-width: 1024px) {
      .settings-grid {
        grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
        gap: 1.25rem;
      }
    }
    .section-title {
      margin: 0 0 0.75rem;
      font-size: 1.05rem;
    }
    .checkbox-row {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      margin-bottom: 1rem;
      font-size: 0.92rem;
      cursor: pointer;
    }
    .row-two {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.75rem;
    }
    .custom-list {
      margin-top: 1rem;
      padding-top: 0.85rem;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
    }
    .custom-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
    }
    .custom-meta {
      display: flex;
      align-items: center;
      gap: 0.4rem;
      margin-top: 0.2rem;
      font-size: 0.82rem;
      color: var(--text-muted);
    }
  `,
})
export class SettingsPageComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly session = inject(SessionService);

  readonly degreeTrack = signal<DegreeTrack>('HONS_IT');
  readonly entryYear = signal<number | null>(null);
  readonly countNonGpa = signal(false);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);

  readonly allCourses = signal<Course[]>([]);
  readonly customCourses = computed(() => this.allCourses().filter((c) => c.is_custom));

  readonly newCode = signal('');
  readonly newTitle = signal('');
  readonly newStatus = signal<CourseStatus>('O');
  readonly newCountsGpa = signal(true);

  ngOnInit(): void {
    this.api.getSettings().subscribe({
      next: (s) => {
        this.degreeTrack.set(s.degree_track);
        this.entryYear.set(s.entry_academic_year);
        this.countNonGpa.set(s.count_nongpa_credits);
      },
      error: (err) => this.error.set(extractErrorMessage(err)),
    });
    this.loadCourses();
  }

  loadCourses(): void {
    this.api.listCourses().subscribe({
      next: (list) => this.allCourses.set(list),
    });
  }

  saveSettings(): void {
    this.saving.set(true);
    this.error.set(null);
    this.api
      .updateSettings({
        degree_track: this.degreeTrack(),
        entry_academic_year: this.entryYear(),
        count_nongpa_credits: this.countNonGpa(),
      })
      .subscribe({
        next: () => {
          this.saving.set(false);
          this.session.showToast('Settings saved');
        },
        error: (err) => {
          this.saving.set(false);
          this.error.set(extractErrorMessage(err));
        },
      });
  }

  addCustomCourse(): void {
    this.error.set(null);
    this.api
      .createCourse({
        code: this.newCode().trim(),
        title: this.newTitle().trim(),
        status: this.newStatus(),
        counts_gpa: this.newCountsGpa(),
      })
      .subscribe({
        next: (c) => {
          this.newCode.set('');
          this.newTitle.set('');
          this.session.showToast(`Added ${c.code}`);
          this.loadCourses();
        },
        error: (err) => this.error.set(extractErrorMessage(err)),
      });
  }

  deleteCustomCourse(code: string): void {
    this.error.set(null);
    this.api.deleteCourse(code).subscribe({
      next: () => {
        this.session.showToast(`Deleted ${code}`);
        this.loadCourses();
      },
      error: (err) => this.error.set(extractErrorMessage(err)),
    });
  }
}
