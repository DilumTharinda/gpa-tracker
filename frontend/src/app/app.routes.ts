import { Routes } from '@angular/router';
import { DashboardPageComponent } from './features/dashboard/dashboard.page';
import { EligibilityPageComponent } from './features/eligibility/eligibility.page';
import { PlannerPageComponent } from './features/planner/planner.page';
import { ResultsPageComponent } from './features/results/results.page';
import { SettingsPageComponent } from './features/settings/settings.page';

export const routes: Routes = [
  { path: '', component: DashboardPageComponent, title: 'Dashboard · GPA Tracker' },
  { path: 'results', component: ResultsPageComponent, title: 'Results · GPA Tracker' },
  { path: 'planner', component: PlannerPageComponent, title: 'Planner · GPA Tracker' },
  { path: 'eligibility', component: EligibilityPageComponent, title: 'Eligibility · GPA Tracker' },
  { path: 'settings', component: SettingsPageComponent, title: 'Settings · GPA Tracker' },
  { path: '**', redirectTo: '' },
];
