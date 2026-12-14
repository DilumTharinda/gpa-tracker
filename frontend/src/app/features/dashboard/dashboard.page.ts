import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { EligibilityResponse, GpaResponse } from '../../core/models';
import { extractErrorMessage } from '../../core/error.interceptor';
import { GpaBadgeComponent } from '../../shared/gpa-badge.component';
import { StatusChipComponent } from '../../shared/status-chip.component';

@Component({
  selector: 'app-dashboard-page',
  standalone: true,
  imports: [RouterLink, GpaBadgeComponent, StatusChipComponent],
  template: `
    <div class="dashboard">
      @if (error()) {
        <div class="alert alert-danger">{{ error() }}</div>
      }

      <section class="hero card" aria-label="Overall GPA">
        <div class="hero-top">
          <div>
            <div class="eyebrow">Overall GPA</div>
            <app-gpa-badge [gpa]="gpa()?.overall?.gpa ?? null" size="lg" />
          </div>
          <a routerLink="/results" [queryParams]="{ add: '1' }" class="btn btn-primary">
            + Add result
          </a>
        </div>
        <div class="hero-meta">
          <span>{{ gpa()?.overall?.counted_credits ?? 0 }} counted credits</span>
          @if (eligibility(); as elg) {
            <span>· {{ elg.track === 'HONS_IT' ? 'BSc Hons (IT)' : 'BSc (IT)' }}</span>
          }
        </div>
      </section>

      <div class="dash-grid">
        <div class="dash-main">
          <section class="section">
            <h2 class="section-title">By Year</h2>
            <div class="year-grid">
              @for (y of [1, 2, 3, 4]; track y) {
                <a class="tile card" routerLink="/results" [queryParams]="{ year: y }">
                  <div class="tile-label">Year {{ y }}</div>
                  <app-gpa-badge [gpa]="yearGpa(y)?.gpa ?? null" />
                  <div class="tile-sub">{{ yearGpa(y)?.counted_credits ?? 0 }} cr</div>
                </a>
              }
            </div>
          </section>

          @if ((gpa()?.by_semester?.length ?? 0) > 0) {
            <section class="section">
              <h2 class="section-title">By Semester</h2>
              <div class="sem-strip">
                @for (s of gpa()!.by_semester; track s.semester) {
                  <a
                    class="sem-pill card"
                    routerLink="/results"
                    [queryParams]="{ semester: s.semester }"
                  >
                    <span class="sem-label">Sem {{ s.semester }}</span>
                    <app-gpa-badge [gpa]="s.gpa" />
                    <span class="tile-sub">{{ s.counted_credits }} cr</span>
                  </a>
                }
              </div>
            </section>
          }
        </div>

        <div class="dash-side">
          @if (eligibility(); as elg) {
            <section class="section">
              <div class="section-header">
                <h2 class="section-title">Class Progress</h2>
                <a routerLink="/eligibility" class="link">Full breakdown →</a>
              </div>
              <div class="class-list card">
                @for (cl of elg.classes; track cl.name) {
                  <div class="class-row">
                    <span class="class-name">{{ cl.name }}</span>
                    <app-status-chip [status]="cl.status" />
                  </div>
                }
              </div>
            </section>
          }

          <section class="quick-links">
            <a routerLink="/planner" class="card quick-card">
              <strong>Target GPA Planner</strong>
              <span class="muted">See grades needed to hit 3.00, 3.30, or 3.70</span>
            </a>
            <a routerLink="/eligibility" class="card quick-card">
              <strong>Degree Eligibility</strong>
              <span class="muted">Track credit and compulsory unit criteria</span>
            </a>
          </section>
        </div>
      </div>
    </div>
  `,
  styles: `
    .dashboard {
      display: flex;
      flex-direction: column;
      gap: 1.1rem;
    }
    .dash-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 1rem;
    }
    .dash-main,
    .dash-side {
      display: flex;
      flex-direction: column;
      gap: 1rem;
      min-width: 0;
    }
    @media (min-width: 1080px) {
      .dash-grid {
        grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
        align-items: start;
        gap: 1.25rem;
      }
      .sem-strip {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
        overflow-x: visible;
      }
      .quick-links {
        grid-template-columns: 1fr;
      }
    }
    .hero {
      background: var(--hero-bg);
    }
    .hero-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 0.75rem;
    }
    .eyebrow {
      font-size: 0.82rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-muted);
      margin-bottom: 0.25rem;
    }
    .hero-meta {
      margin-top: 0.5rem;
      font-size: 0.9rem;
      color: var(--text-muted);
      display: flex;
      gap: 0.4rem;
      flex-wrap: wrap;
    }
    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 0.5rem;
    }
    .section-title {
      margin: 0 0 0.5rem;
      font-size: 1rem;
      font-weight: 700;
    }
    .link {
      font-size: 0.88rem;
      color: var(--primary);
      text-decoration: none;
      font-weight: 600;
    }
    .year-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.65rem;
    }
    @media (min-width: 640px) {
      .year-grid {
        grid-template-columns: repeat(4, 1fr);
      }
    }
    .tile {
      display: flex;
      flex-direction: column;
      gap: 0.2rem;
      text-decoration: none;
      color: inherit;
    }
    .tile:hover {
      border-color: var(--primary);
    }
    .tile-label {
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text-muted);
    }
    .tile-sub {
      font-size: 0.8rem;
      color: var(--text-muted);
    }
    .sem-strip {
      display: flex;
      gap: 0.55rem;
      overflow-x: auto;
      padding-bottom: 0.25rem;
    }
    .sem-pill {
      min-width: 96px;
      display: flex;
      flex-direction: column;
      gap: 0.15rem;
      text-decoration: none;
      color: inherit;
      padding: 0.7rem 0.85rem;
    }
    .sem-label {
      font-size: 0.8rem;
      font-weight: 600;
      color: var(--text-muted);
    }
    .class-list {
      display: flex;
      flex-direction: column;
      gap: 0.6rem;
    }
    .class-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .class-name {
      font-weight: 600;
    }
    .quick-links {
      display: grid;
      grid-template-columns: 1fr;
      gap: 0.65rem;
    }
    @media (min-width: 640px) {
      .quick-links {
        grid-template-columns: repeat(2, 1fr);
      }
    }
    .quick-card {
      display: flex;
      flex-direction: column;
      gap: 0.25rem;
      text-decoration: none;
      color: inherit;
    }
    .quick-card:hover {
      border-color: var(--primary);
    }
  `,
})
export class DashboardPageComponent implements OnInit {
  private readonly api = inject(ApiService);

  readonly gpa = signal<GpaResponse | null>(null);
  readonly eligibility = signal<EligibilityResponse | null>(null);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.api.getGpa().subscribe({
      next: (data) => this.gpa.set(data),
      error: (err) => this.error.set(extractErrorMessage(err)),
    });
    this.api.getEligibility().subscribe({
      next: (data) => this.eligibility.set(data),
      error: () => {},
    });
  }

  yearGpa(year: number) {
    return this.gpa()?.by_year.find((y) => y.year === year) ?? null;
  }
}
