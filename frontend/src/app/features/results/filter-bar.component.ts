import { Component, computed, input, output } from '@angular/core';
import { CourseStatus, ResultFilters } from '../../core/models';

@Component({
  selector: 'app-filter-bar',
  standalone: true,
  template: `
    <div class="filter-bar card" role="region" aria-label="Filter results">
      <div class="chip-row">
        <span class="row-label">Year</span>
        <div class="chips">
          <button
            type="button"
            class="filter-chip"
            [class.active]="filters().year === null"
            (click)="setYear(null)"
          >
            All
          </button>
          @for (y of years; track y) {
            <button
              type="button"
              class="filter-chip"
              [class.active]="filters().year === y"
              (click)="setYear(y)"
            >
              {{ y }}
            </button>
          }
        </div>
      </div>

      <div class="chip-row">
        <span class="row-label">Sem</span>
        <div class="chips">
          <button
            type="button"
            class="filter-chip"
            [class.active]="filters().semester === null"
            (click)="setSemester(null)"
          >
            All
          </button>
          @for (s of availableSemesters(); track s) {
            <button
              type="button"
              class="filter-chip"
              [class.active]="filters().semester === s"
              (click)="setSemester(s)"
            >
              {{ s }}
            </button>
          }
        </div>
      </div>

      <div class="chip-row">
        <span class="row-label">Status</span>
        <div class="chips">
          <button
            type="button"
            class="filter-chip"
            [class.active]="filters().status === null"
            (click)="setStatus(null)"
          >
            All
          </button>
          @for (st of statuses; track st) {
            <button
              type="button"
              class="filter-chip"
              [class.active]="filters().status === st"
              (click)="setStatus(st)"
            >
              {{ st }}
            </button>
          }
        </div>
      </div>

      <div class="search-row">
        <label for="results-search" class="sr-only">Search code or title</label>
        <input
          id="results-search"
          type="search"
          placeholder="Search course code or title…"
          [value]="filters().q"
          (input)="onSearch($event)"
        />
      </div>
    </div>
  `,
  styles: `
    .filter-bar {
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
      margin-bottom: 0.9rem;
    }
    .chip-row {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      flex-wrap: wrap;
    }
    .row-label {
      width: 3.5rem;
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text-muted);
    }
    .chips {
      display: flex;
      gap: 0.35rem;
      flex-wrap: wrap;
    }
    .filter-chip {
      padding: 0.3rem 0.7rem;
      min-height: 32px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      font-size: 0.85rem;
      font-weight: 500;
      cursor: pointer;
    }
    .filter-chip.active {
      background: var(--primary);
      border-color: var(--primary);
      color: #ffffff;
    }
    .search-row input {
      width: 100%;
      padding: 0.5rem 0.75rem;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      min-height: 40px;
    }
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
      white-space: nowrap;
    }
  `,
})
export class FilterBarComponent {
  readonly years = [1, 2, 3, 4];
  readonly statuses: CourseStatus[] = ['C', 'O', 'A'];

  readonly filters = input.required<ResultFilters>();
  readonly filtersChange = output<ResultFilters>();

  readonly availableSemesters = computed(() => {
    const year = this.filters().year;
    if (year === null) {
      return [1, 2, 3, 4, 5, 6, 7, 8];
    }
    return [2 * (year - 1) + 1, 2 * (year - 1) + 2];
  });

  setYear(year: number | null): void {
    const current = this.filters();
    let nextSem = current.semester;
    if (year !== null && nextSem !== null) {
      const valid = [2 * (year - 1) + 1, 2 * (year - 1) + 2];
      if (!valid.includes(nextSem)) {
        nextSem = null;
      }
    }
    this.filtersChange.emit({ ...current, year, semester: nextSem });
  }

  setSemester(semester: number | null): void {
    this.filtersChange.emit({ ...this.filters(), semester });
  }

  setStatus(status: CourseStatus | null): void {
    this.filtersChange.emit({ ...this.filters(), status });
  }

  onSearch(event: Event): void {
    const q = (event.target as HTMLInputElement).value;
    this.filtersChange.emit({ ...this.filters(), q });
  }
}
