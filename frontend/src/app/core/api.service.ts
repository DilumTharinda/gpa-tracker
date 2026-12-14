import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, shareReplay, tap } from 'rxjs';
import {
  Attempt,
  Course,
  CourseCreate,
  EligibilityResponse,
  GpaResponse,
  MeResponse,
  PlannerResponse,
  ResultCreate,
  ResultCreateResponse,
  ResultFilters,
  ResultsListResponse,
  ResultUpdate,
  Settings,
  SettingsUpdate,
  TurnstileConfig,
  TurnstileVerifyResponse,
} from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private coursesCache$: Observable<Course[]> | null = null;

  getMe(): Observable<MeResponse> {
    return this.http.get<MeResponse>('/api/me');
  }

  getSettings(): Observable<Settings> {
    return this.http.get<Settings>('/api/settings');
  }

  updateSettings(payload: SettingsUpdate): Observable<Settings> {
    return this.http.put<Settings>('/api/settings', payload);
  }

  listCourses(filters?: Partial<ResultFilters>): Observable<Course[]> {
    const hasFilters =
      filters &&
      (filters.year != null ||
        filters.semester != null ||
        Boolean(filters.status) ||
        Boolean(filters.q && filters.q.trim()));
    if (!hasFilters) {
      if (!this.coursesCache$) {
        this.coursesCache$ = this.http
          .get<Course[]>('/api/courses')
          .pipe(shareReplay({ bufferSize: 1, refCount: false }));
      }
      return this.coursesCache$;
    }
    return this.http.get<Course[]>('/api/courses', { params: this.buildFilterParams(filters) });
  }

  invalidateCoursesCache(): void {
    this.coursesCache$ = null;
  }

  createCourse(payload: CourseCreate): Observable<Course> {
    return this.http
      .post<Course>('/api/courses', payload)
      .pipe(tap(() => this.invalidateCoursesCache()));
  }

  updateCourse(code: string, payload: Partial<Omit<CourseCreate, 'code'>>): Observable<Course> {
    return this.http
      .patch<Course>(`/api/courses/${encodeURIComponent(code)}`, payload)
      .pipe(tap(() => this.invalidateCoursesCache()));
  }

  deleteCourse(code: string): Observable<void> {
    return this.http
      .delete<void>(`/api/courses/${encodeURIComponent(code)}`)
      .pipe(tap(() => this.invalidateCoursesCache()));
  }

  listResults(filters?: Partial<ResultFilters>): Observable<ResultsListResponse> {
    return this.http.get<ResultsListResponse>('/api/results', {
      params: this.buildFilterParams(filters),
    });
  }

  createResult(payload: ResultCreate): Observable<ResultCreateResponse> {
    return this.http.post<ResultCreateResponse>('/api/results', payload);
  }

  updateResult(id: number, payload: ResultUpdate): Observable<Attempt> {
    return this.http.patch<Attempt>(`/api/results/${id}`, payload);
  }

  deleteResult(id: number): Observable<void> {
    return this.http.delete<void>(`/api/results/${id}`);
  }

  getGpa(filters?: Partial<ResultFilters>): Observable<GpaResponse> {
    return this.http.get<GpaResponse>('/api/gpa', { params: this.buildFilterParams(filters) });
  }

  calculatePlan(target_gpa: number, planned_credits: number): Observable<PlannerResponse> {
    return this.http.post<PlannerResponse>('/api/planner', { target_gpa, planned_credits });
  }

  getEligibility(): Observable<EligibilityResponse> {
    return this.http.get<EligibilityResponse>('/api/eligibility');
  }

  getTurnstileConfig(): Observable<TurnstileConfig> {
    return this.http.get<TurnstileConfig>('/api/turnstile/config');
  }

  verifyTurnstile(token: string): Observable<TurnstileVerifyResponse> {
    return this.http.post<TurnstileVerifyResponse>('/api/turnstile/verify', { token });
  }

  private buildFilterParams(filters?: Partial<ResultFilters>): HttpParams {
    let params = new HttpParams();
    if (!filters) return params;
    if (filters.year != null) params = params.set('year', String(filters.year));
    if (filters.semester != null) params = params.set('semester', String(filters.semester));
    if (filters.status) params = params.set('status', filters.status);
    if (filters.q && filters.q.trim()) params = params.set('q', filters.q.trim());
    return params;
  }
}
