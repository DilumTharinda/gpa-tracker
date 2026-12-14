import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService } from '../../core/api.service';
import { extractErrorMessage } from '../../core/error.interceptor';
import { EligibilityResponse } from '../../core/models';
import { StatusChipComponent } from '../../shared/status-chip.component';

@Component({
  selector: 'app-eligibility-page',
  standalone: true,
  imports: [StatusChipComponent],
  template: `
    <div class="eligibility-page">
      <div class="header-row">
        <h1 class="page-title">Eligibility Tracker</h1>
        @if (report(); as r) {
          <span class="track-pill">
            {{ r.track === 'HONS_IT' ? 'BSc Hons (IT) · 4-Year' : 'BSc (IT) · 3-Year' }}
          </span>
        }
      </div>

      @if (error()) {
        <div class="alert alert-danger" role="alert">{{ error() }}</div>
      }

      <div class="tabs" role="tablist">
        <button
          type="button"
          role="tab"
          class="tab-btn"
          [class.active]="activeTab() === 'degree'"
          [attr.aria-selected]="activeTab() === 'degree'"
          (click)="activeTab.set('degree')"
        >
          Degree Rules
        </button>
        <button
          type="button"
          role="tab"
          class="tab-btn"
          [class.active]="activeTab() === 'classes'"
          [attr.aria-selected]="activeTab() === 'classes'"
          (click)="activeTab.set('classes')"
        >
          Classes
        </button>
      </div>

      @if (report(); as r) {
        @if (activeTab() === 'degree') {
          <div class="list">
            @for (c of r.criteria; track c.id) {
              <article class="card item-card">
                <div class="item-top">
                  <div>
                    <span class="rule-id">{{ c.id }}</span>
                    <strong>{{ c.title }}</strong>
                  </div>
                  <app-status-chip [status]="c.status" />
                </div>
                <p class="detail">{{ c.detail }}</p>
              </article>
            }
          </div>
        } @else {
          <div class="list">
            @for (cl of r.classes; track cl.name) {
              <article class="card item-card">
                <div class="item-top">
                  <strong>{{ cl.name }}</strong>
                  <app-status-chip [status]="cl.status" />
                </div>
                @if (cl.blocking.length > 0) {
                  <p class="detail">Pending / blocking: {{ cl.blocking.join(', ') }}</p>
                } @else {
                  <p class="detail">All criteria currently met.</p>
                }
              </article>
            }
          </div>
        }

        @for (note of r.notes; track note) {
          <div class="alert alert-info">{{ note }}</div>
        }
      }
    </div>
  `,
  styles: `
    .eligibility-page {
      display: flex;
      flex-direction: column;
      gap: 0.9rem;
    }
    .header-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
    }
    .header-row .page-title {
      margin: 0;
    }
    .track-pill {
      font-size: 0.85rem;
      font-weight: 600;
      padding: 0.25rem 0.7rem;
      border-radius: 999px;
      background: var(--primary-soft);
      color: var(--primary);
    }
    .tabs {
      display: flex;
      gap: 0.5rem;
    }
    .tab-btn {
      flex: 1;
      min-height: 40px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface);
      font-weight: 600;
      cursor: pointer;
    }
    .tab-btn.active {
      background: var(--primary);
      border-color: var(--primary);
      color: #ffffff;
    }
    .list {
      display: grid;
      grid-template-columns: 1fr;
      gap: 0.7rem;
    }
    @media (min-width: 1024px) {
      .list {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.9rem;
      }
    }
    .item-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 0.5rem;
    }
    .rule-id {
      display: inline-block;
      margin-right: 0.45rem;
      font-size: 0.8rem;
      font-weight: 700;
      color: var(--primary);
    }
    .detail {
      margin: 0.45rem 0 0;
      font-size: 0.88rem;
      color: var(--text-muted);
    }
  `,
})
export class EligibilityPageComponent implements OnInit {
  private readonly api = inject(ApiService);

  readonly report = signal<EligibilityResponse | null>(null);
  readonly activeTab = signal<'degree' | 'classes'>('degree');
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.api.getEligibility().subscribe({
      next: (data) => this.report.set(data),
      error: (err) => this.error.set(extractErrorMessage(err)),
    });
  }
}
