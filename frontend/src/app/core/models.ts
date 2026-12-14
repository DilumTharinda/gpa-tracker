export type Grade =
  | 'A+'
  | 'A'
  | 'A-'
  | 'B+'
  | 'B'
  | 'B-'
  | 'C+'
  | 'C'
  | 'C-'
  | 'D+'
  | 'D'
  | 'E'
  | 'PASS'
  | 'FAIL';

export const ALL_GRADES: readonly Grade[] = [
  'A+',
  'A',
  'A-',
  'B+',
  'B',
  'B-',
  'C+',
  'C',
  'C-',
  'D+',
  'D',
  'E',
];

export const PASS_FAIL_GRADES: readonly Grade[] = ['PASS', 'FAIL'];

export type CourseStatus = 'C' | 'O' | 'A';
export type DegreeTrack = 'BSC_IT' | 'HONS_IT';
export type EligibilityStatus = 'met' | 'not_met' | 'in_progress' | 'unknown';
export type PlannerStatus = 'secured' | 'achievable' | 'not_achievable';

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
  };
}

export interface MeResponse {
  email: string;
}

export interface Settings {
  degree_track: DegreeTrack;
  entry_academic_year: number | null;
  count_nongpa_credits: boolean;
  updated_at: string;
}

export interface SettingsUpdate {
  degree_track?: DegreeTrack;
  entry_academic_year?: number | null;
  count_nongpa_credits?: boolean;
}

export interface Course {
  code: string;
  title: string;
  level: number;
  sem_digit: number;
  credits: number;
  status: CourseStatus;
  counts_gpa: boolean;
  is_custom: boolean;
}

export interface CourseCreate {
  code: string;
  title: string;
  status: CourseStatus;
  counts_gpa: boolean;
}

export interface Attempt {
  id: number;
  attempt: number;
  grade: Grade;
  academic_year: string | null;
  semester_taken: number | null;
}

export interface ResultCourseItem {
  course: Course;
  overall_semester: number | null;
  attempts: Attempt[];
  effective_grade: Grade;
  effective_points: number;
  is_capped: boolean;
}

export interface ResultsListResponse {
  filters: Record<string, number | string>;
  items: ResultCourseItem[];
  summary: {
    courses: number;
    counted_credits: number;
    gpa: number | null;
  };
}

export interface ResultCreate {
  course_code: string;
  grade: Grade;
  attempt?: number | null;
  academic_year?: string | null;
  semester_taken?: number | null;
}

export interface ResultCreateResponse {
  result: Attempt;
  course_code: string;
  warnings: string[];
}

export interface ResultUpdate {
  grade?: Grade;
  attempt?: number;
  academic_year?: string | null;
  semester_taken?: number | null;
}

export interface GpaResponse {
  overall: {
    gpa: number | null;
    counted_credits: number;
    total_points: number;
  };
  by_year: Array<{ year: number; gpa: number | null; counted_credits: number }>;
  by_semester: Array<{ semester: number; gpa: number | null; counted_credits: number }>;
  filtered?: {
    year?: number | null;
    semester?: number | null;
    status?: CourseStatus | null;
    q?: string | null;
    gpa: number | null;
    counted_credits: number;
  } | null;
}

export interface PlannerResponse {
  current: { gpa: number | null; counted_credits: number };
  target_gpa: number;
  planned_credits: number;
  required_avg_gp: number;
  lowest_grade_needed: Grade | null;
  status: PlannerStatus;
  max_achievable_gpa: number;
  shortcuts: Array<{
    label: string;
    target_gpa: number;
    required_avg_gp: number;
    lowest_grade_needed: Grade | null;
    status: PlannerStatus;
  }>;
}

export interface CriterionResult {
  id: string;
  title: string;
  status: EligibilityStatus;
  current: number | null;
  required: number | null;
  detail: string;
}

export interface ClassEligibility {
  name: string;
  status: EligibilityStatus;
  blocking: string[];
}

export interface EligibilityResponse {
  track: DegreeTrack;
  criteria: CriterionResult[];
  classes: ClassEligibility[];
  notes: string[];
}

export interface ResultFilters {
  year: number | null;
  semester: number | null;
  status: CourseStatus | null;
  q: string;
}

export interface TurnstileConfig {
  enabled: boolean;
  site_key: string | null;
}

export interface TurnstileVerifyResponse {
  verified: boolean;
}
