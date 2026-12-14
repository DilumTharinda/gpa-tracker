import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { extractErrorMessage } from '../../core/error.interceptor';
import { PlannerResponse } from '../../core/models';
import { GpaBadgeComponent } from '../../shared/gpa-badge.component';
import { StatusChipComponent } from '../../shared/status-chip.component';

@Component({
  selector: 'app-planner-page',
  standalone: true,
  imports: [FormsModule, GpaBadgeComponent, StatusChipComponent],
  template: `
    <div class="planner-page">
      <h1 class="page-title">Target GPA Planner</h1>

      @if (error()) {
        <div class="alert alert-danger" role="alert">{{ error() }}</div>
      }

      <div class="planner-grid">
        <div class="planner-col">
          <form class="card form-card" (ngSubmit)="calculate()">
            <div class="shortcuts-row" aria-label="Quick target shortcuts">
              @for (t of quickTargets; track t.value) {
                <button
                  type="button"
                  class="btn btn-sm"
                  [class.btn-primary]="targetGpa() === t.value"
                  (click)="applyTarget(t.value)"
                >
                  {{ t.label }}
                </button>
              }
            </div>

            <div class="inputs-grid">
              <div class="field">
                <label for="target-gpa">Target GPA (0.00 – 4.00)</label>
                <input
                  id="target-gpa"
                  type="number"
                  step="0.01"
                  min="0"
                  max="4"
                  [ngModel]="targetGpa()"
                  (ngModelChange)="targetGpa.set(+$event)"
                  name="targetGpa"
                  required
                />
              </div>
              <div class="field">
                <label for="planned-credits">Planned remaining credits</label>
                <input
                  id="planned-credits"
                  type="number"
                  min="1"
                  step="1"
                  [ngModel]="plannedCredits()"
                  (ngModelChange)="plannedCredits.set(+$event)"
                  name="plannedCredits"
                  required
                />
              </div>
            </div>

            <button type="submit" class="btn btn-primary" [disabled]="loading()">
              {{ loading() ? 'Calculating…' : 'Calculate' }}
            </button>
          </form>

          @if (result(); as r) {
            <section class="card result-card">
              <div class="result-header">
                <div>
                  <div class="muted">Required average grade point</div>
                  <app-gpa-badge [gpa]="r.required_avg_gp" size="lg" />
                </div>
                <app-status-chip [status]="r.status" />
              </div>

              <dl class="stats">
                <div>
                  <dt>Lowest grade needed</dt>
                  <dd>{{ r.lowest_grade_needed ?? 'Not achievable (> 4.0)' }}</dd>
                </div>
                <div>
                  <dt>Current GPA</dt>
                  <dd>
                    {{ r.current.gpa !== null ? r.current.gpa.toFixed(2) : '—' }}
                    ({{ r.current.counted_credits }} cr)
                  </dd>
                </div>
                <div>
                  <dt>Max achievable GPA</dt>
                  <dd>{{ r.max_achievable_gpa.toFixed(2) }}</dd>
                </div>
              </dl>
            </section>
          }
        </div>

        @if (result(); as r) {
          <section class="card">
            <h2 class="section-title">All class thresholds ({{ r.planned_credits }} remaining cr)</h2>
            <div class="shortcut-list">
              @for (s of r.shortcuts; track s.label) {
                <div class="shortcut-row">
                  <div>
                    <strong>{{ s.label }}</strong>
                    <div class="muted">
                      Needs {{ s.required_avg_gp.toFixed(2) }}
                      @if (s.lowest_grade_needed) {
                        (avg {{ s.lowest_grade_needed }})
                      }
                    </div>
                  </div>
                  <app-status-chip [status]="s.status" />
                </div>
              }
            </div>
          </section>
        }
      </div>
    </div>
  `,
  styles: `
    .planner-page {
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }
    .planner-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 1rem;
      align-items: start;
    }
    .planner-col {
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }
    @media (min-width: 1024px) {
      .planner-grid {
        grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
        gap: 1.25rem;
      }
    }
    .shortcuts-row {
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
      margin-bottom: 0.9rem;
    }
    .inputs-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 0.75rem;
    }
    @media (min-width: 520px) {
      .inputs-grid {
        grid-template-columns: 1fr 1fr;
      }
    }
    .result-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 0.75rem;
    }
    .stats {
      margin: 1rem 0 0;
      padding-top: 0.85rem;
      border-top: 1px solid var(--border);
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 0.75rem;
    }
    .stats dt {
      font-size: 0.8rem;
      color: var(--text-muted);
    }
    .stats dd {
      margin: 0.15rem 0 0;
      font-weight: 700;
    }
    .section-title {
      margin: 0 0 0.75rem;
      font-size: 1rem;
    }
    .shortcut-list {
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
    }
    .shortcut-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      padding-bottom: 0.55rem;
      border-bottom: 1px solid var(--border);
    }
    .shortcut-row:last-child {
      border-bottom: 0;
      padding-bottom: 0;
    }
  `,
})
export class PlannerPageComponent implements OnInit {
  private readonly api = inject(ApiService);

  readonly quickTargets = [
    { label: 'Pass (2.00)', value: 2.0 },
    { label: '2nd Lower (3.00)', value: 3.0 },
    { label: '2nd Upper (3.30)', value: 3.3 },
    { label: 'First (3.70)', value: 3.7 },
  ];

  readonly targetGpa = signal(3.3);
  readonly plannedCredits = signal(30);
  readonly result = signal<PlannerResponse | null>(null);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.calculate();
  }

  applyTarget(value: number): void {
    this.targetGpa.set(value);
    this.calculate();
  }

  calculate(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.calculatePlan(this.targetGpa(), this.plannedCredits()).subscribe({
      next: (res) => {
        this.result.set(res);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(extractErrorMessage(err));
        this.loading.set(false);
      },
    });
  }
}
