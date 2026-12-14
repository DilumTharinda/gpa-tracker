import { TestBed } from '@angular/core/testing';
import { FilterBarComponent } from './features/results/filter-bar.component';
import { ResultFormDialogComponent } from './features/results/result-form.dialog';
import { Course, ResultFilters } from './core/models';

const SAMPLE_COURSES: Course[] = [
  {
    code: 'INTE 21323',
    title: 'Web Application Development',
    level: 2,
    sem_digit: 1,
    credits: 3,
    status: 'C',
    counts_gpa: true,
    is_custom: false,
  },
  {
    code: 'GNCT 13212',
    title: 'Personal Progress Development I',
    level: 1,
    sem_digit: 3,
    credits: 2,
    status: 'C',
    counts_gpa: false,
    is_custom: false,
  },
];

describe('FilterBarComponent', () => {
  it('limits semester choices to the selected year', () => {
    const fixture = TestBed.createComponent(FilterBarComponent);
    const filters: ResultFilters = { year: 2, semester: null, status: null, q: '' };
    fixture.componentRef.setInput('filters', filters);
    fixture.detectChanges();

    expect(fixture.componentInstance.availableSemesters()).toEqual([3, 4]);
  });

  it('shows all 8 semesters when year is null', () => {
    const fixture = TestBed.createComponent(FilterBarComponent);
    const filters: ResultFilters = { year: null, semester: null, status: null, q: '' };
    fixture.componentRef.setInput('filters', filters);
    fixture.detectChanges();

    expect(fixture.componentInstance.availableSemesters()).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
  });
});

describe('ResultFormDialogComponent', () => {
  it('shows derived course info for INTE 21323', () => {
    const fixture = TestBed.createComponent(ResultFormDialogComponent);
    fixture.componentRef.setInput('courses', SAMPLE_COURSES);
    fixture.detectChanges();

    fixture.componentInstance.selectCourse(SAMPLE_COURSES[0]);
    expect(fixture.componentInstance.derivedInfoLine()).toContain('Year 2 · Sem 3 · 3 credits');
    expect(fixture.componentInstance.needsSemester()).toBe(false);
  });

  it('blocks saving a sem_digit 3 course until a semester is chosen', () => {
    const fixture = TestBed.createComponent(ResultFormDialogComponent);
    fixture.componentRef.setInput('courses', SAMPLE_COURSES);
    fixture.detectChanges();

    fixture.componentInstance.selectCourse(SAMPLE_COURSES[1]);
    fixture.componentInstance.grade.set('PASS');
    expect(fixture.componentInstance.isPassFail()).toBe(true);
    expect(fixture.componentInstance.needsSemester()).toBe(true);
    expect(fixture.componentInstance.disabledReason()).toContain('Pick the semester');

    fixture.componentInstance.semesterTaken.set(2);
    expect(fixture.componentInstance.disabledReason()).toBeNull();
  });
});
